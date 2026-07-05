#!/usr/bin/env python3
"""Inventory local Codex sessions that mention a repository path."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
from pathlib import Path
from typing import Any


DEFAULT_CODEX_HOME = Path.home() / ".codex"
SESSION_ID_RE = re.compile(r"019[0-9a-fA-F-]{32,}")
BRANCH_RE = re.compile(
    r"(?:##\s*|branch[:=\s]+|on branch\s+)([A-Za-z0-9._/\-]+)",
    re.IGNORECASE,
)


def iter_session_files(codex_home: Path) -> list[Path]:
    files: list[Path] = []
    for base in (
        codex_home / "sessions",
        codex_home / "archived_sessions",
        codex_home / "memories" / "rollout_summaries",
    ):
        if base.exists():
            files.extend(path for path in base.rglob("*.jsonl") if path.is_file())
            files.extend(path for path in base.rglob("*.md") if path.is_file())
    for name in ("session_index.jsonl", "history.jsonl"):
        path = codex_home / name
        if path.exists():
            files.append(path)
    return sorted(set(files), key=lambda path: path.stat().st_mtime, reverse=True)


def load_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def json_lines(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if path.suffix != ".jsonl":
        return records
    for line in load_text(path).splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            records.append(value)
    return records


def find_session_id(text: str, path: Path) -> str:
    for match in SESSION_ID_RE.findall(text):
        return match
    return path.stem


def find_branch(text: str) -> str:
    match = BRANCH_RE.search(text)
    return match.group(1).rstrip(".,;:)") if match else "unknown"


def modified_files(text: str, repo: Path) -> list[str]:
    repo_text = str(repo)
    pattern = re.compile(re.escape(repo_text) + r"/[^\s\"'`<>:]+")
    paths: set[str] = set()
    for match in pattern.findall(text):
        rel = match[len(repo_text) + 1 :].rstrip(".,);]")
        if not rel or rel.startswith(".codex/"):
            continue
        if len(rel) > 180:
            continue
        paths.add(rel)
    return sorted(paths)[:25]


def extract_messages(records: list[dict[str, Any]]) -> list[str]:
    previews: list[str] = []

    def walk(value: Any) -> None:
        if len(previews) >= 8:
            return
        if isinstance(value, dict):
            for key, item in value.items():
                if key in {"content", "text", "message"} and isinstance(item, str):
                    text = " ".join(item.split())
                    if 30 <= len(text) <= 500:
                        previews.append(text)
                else:
                    walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    for record in records[:200]:
        walk(record)
        if len(previews) >= 8:
            break
    return previews


def status_from_text(text: str) -> str:
    lowered = text.casefold()
    if "blocked" in lowered or "bloque" in lowered:
        return "blocked_or_has_blockers"
    if "complete" in lowered or "success" in lowered or "conclu" in lowered:
        return "completed_or_summarized"
    if "pending" in lowered or "todo" in lowered:
        return "has_pending_work"
    return "unknown"


def summarize_file(path: Path, repo: Path) -> dict[str, Any] | None:
    text = load_text(path)
    if str(repo) not in text:
        return None
    records = json_lines(path)
    stat = path.stat()
    messages = extract_messages(records)
    preview = messages[0] if messages else "Repository path matched; preview not available."
    return {
        "session_name": path.stem,
        "session_id": find_session_id(text, path),
        "source": str(path),
        "repository": str(repo),
        "branch": find_branch(text),
        "created": dt.datetime.fromtimestamp(stat.st_ctime).isoformat(timespec="seconds"),
        "last_activity": dt.datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds"),
        "interactions": max(len(records), len(text.splitlines())),
        "files_modified": modified_files(text, repo),
        "status": status_from_text(text),
        "conversation_preview": preview[:320],
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, help="Repository root to match exactly")
    parser.add_argument(
        "--codex-home",
        default=os.environ.get("CODEX_HOME", str(DEFAULT_CODEX_HOME)),
        help="Codex home directory",
    )
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--json", action="store_true", help="Print JSON array")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    repo = Path(args.repo).expanduser().resolve()
    codex_home = Path(args.codex_home).expanduser()
    candidates: list[dict[str, Any]] = []
    for path in iter_session_files(codex_home):
        summary = summarize_file(path, repo)
        if summary:
            candidates.append(summary)
    candidates.sort(
        key=lambda item: (item["last_activity"], item["interactions"]),
        reverse=True,
    )
    candidates = candidates[: args.limit]
    if args.json:
        print(json.dumps(candidates, ensure_ascii=False, indent=2, sort_keys=True))
        return
    if not candidates:
        print(f"No local Codex sessions found for {repo}")
        return
    for index, item in enumerate(candidates, start=1):
        files = ", ".join(item["files_modified"][:8]) or "none detected"
        print(f"{index}. {item['session_name']}")
        print(f"   id: {item['session_id']}")
        print(f"   last_activity: {item['last_activity']}")
        print(f"   branch: {item['branch']}")
        print(f"   interactions: {item['interactions']}")
        print(f"   status: {item['status']}")
        print(f"   files: {files}")
        print(f"   preview: {item['conversation_preview']}")
        print(f"   source: {item['source']}")


if __name__ == "__main__":
    main()
