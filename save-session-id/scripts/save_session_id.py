#!/usr/bin/env python3
"""Record the newest local Codex session pointer."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path


UUID_RE = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
    re.IGNORECASE,
)


def codex_home(value: str | None) -> Path:
    if value:
        return Path(value).expanduser()
    return Path(os.environ.get("CODEX_HOME", "~/.codex")).expanduser()


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def iso_from_mtime(path: Path) -> str:
    return (
        dt.datetime.fromtimestamp(path.stat().st_mtime, dt.timezone.utc)
        .isoformat()
        .replace("+00:00", "Z")
    )


def iter_session_files(home: Path) -> list[Path]:
    files: list[Path] = []
    for name in ("sessions", "archived_sessions"):
        root = home / name
        if root.is_dir():
            files.extend(root.rglob("*.jsonl"))
    return sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)


def read_session_meta(path: Path) -> dict:
    try:
        with path.open("r", encoding="utf-8", errors="replace") as handle:
            for index, line in enumerate(handle):
                if index > 300:
                    break
                try:
                    item = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if item.get("type") == "session_meta":
                    payload = item.get("payload")
                    if isinstance(payload, dict):
                        return payload
    except OSError:
        return {}
    return {}


def session_id_from_path(path: Path) -> str | None:
    matches = UUID_RE.findall(str(path))
    return matches[-1] if matches else None


def newest_session(home: Path) -> tuple[Path, dict]:
    files = iter_session_files(home)
    if not files:
        raise RuntimeError(f"No Codex session JSONL files found under {home}")
    path = files[0]
    return path, read_session_meta(path)


def write_record(home: Path, record: dict) -> None:
    home.mkdir(parents=True, exist_ok=True)
    last_path = home / "last-session.json"
    history_path = home / "session-checkpoints.jsonl"

    last_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with history_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, sort_keys=True) + "\n")


def show_last(home: Path) -> int:
    path = home / "last-session.json"
    if not path.exists():
        print(f"No saved session pointer found at {path}", file=sys.stderr)
        return 1
    print(path.read_text(encoding="utf-8").rstrip())
    return 0


def show_history(home: Path, count: int) -> int:
    path = home / "session-checkpoints.jsonl"
    if not path.exists():
        print(f"No saved session history found at {path}", file=sys.stderr)
        return 1
    lines = path.read_text(encoding="utf-8").splitlines()
    for line in lines[-count:]:
        print(line)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Save the current Codex session ID.")
    parser.add_argument("--codex-home", help="Override CODEX_HOME, defaulting to ~/.codex.")
    parser.add_argument("--cwd", default=os.getcwd(), help="Working directory to store.")
    parser.add_argument("--reason", default="final", help="Why this checkpoint is being saved.")
    parser.add_argument("--note", default="", help="Optional short note.")
    parser.add_argument("--show-last", action="store_true", help="Print ~/.codex/last-session.json.")
    parser.add_argument("--history", type=int, default=0, help="Print the last N checkpoint lines.")
    args = parser.parse_args()

    home = codex_home(args.codex_home)
    if args.show_last:
        return show_last(home)
    if args.history:
        return show_history(home, max(args.history, 1))

    session_path, meta = newest_session(home)
    session_id = meta.get("id") or session_id_from_path(session_path)
    if not session_id:
        raise RuntimeError(f"Could not determine session ID from {session_path}")

    record = {
        "cwd": str(Path(args.cwd).expanduser()),
        "note": args.note,
        "reason": args.reason,
        "saved_at": utc_now(),
        "session_file": str(session_path),
        "session_file_mtime": iso_from_mtime(session_path),
        "session_id": session_id,
    }

    write_record(home, record)
    print(json.dumps(record, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
