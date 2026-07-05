#!/usr/bin/env python3
"""Manage the secure coding Reference Set JSONL file."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any


REQUIRED_FIELDS = {
    "technology",
    "version",
    "official_url",
    "documentation_section",
    "topic",
    "summary",
    "security_recommendations",
    "implementation_recommendations",
    "date_indexed",
    "last_verification",
    "confidence_level",
}

DUPLICATE_KEY = (
    "technology",
    "version",
    "official_url",
    "documentation_section",
    "topic",
)


def repo_root() -> Path:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            check=True,
            capture_output=True,
            text=True,
        )
        return Path(result.stdout.strip())
    except Exception:
        return Path.cwd()


def default_path() -> Path:
    configured = os.environ.get("SECURE_CODING_REFERENCE_SET")
    if configured:
        return Path(configured).expanduser()
    return repo_root() / ".codex" / "reference-set" / "secure-coding.jsonl"


def resolve_path(path: str | None) -> Path:
    return Path(path).expanduser() if path else default_path()


def load_entries(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    entries: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise SystemExit(f"Invalid JSONL at {path}:{line_no}: {exc}") from exc
            if not isinstance(value, dict):
                raise SystemExit(f"Invalid entry at {path}:{line_no}: expected object")
            entries.append(value)
    return entries


def write_entries(path: Path, entries: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for entry in entries:
            handle.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")


def normalize(value: Any) -> str:
    return str(value or "").strip().casefold()


def entry_key(entry: dict[str, Any]) -> tuple[str, ...]:
    return tuple(normalize(entry.get(field)) for field in DUPLICATE_KEY)


def validate_entry(entry: dict[str, Any]) -> dict[str, Any]:
    today = dt.date.today().isoformat()
    entry = dict(entry)
    entry.setdefault("date_indexed", today)
    entry.setdefault("last_verification", today)
    entry.setdefault("confidence_level", "medium")
    missing = sorted(field for field in REQUIRED_FIELDS if field not in entry)
    if missing:
        raise SystemExit(f"Missing required fields: {', '.join(missing)}")
    if entry["confidence_level"] not in {"high", "medium", "low"}:
        raise SystemExit("confidence_level must be high, medium, or low")
    for field in ("security_recommendations", "implementation_recommendations"):
        if not isinstance(entry[field], list):
            raise SystemExit(f"{field} must be a list")
    return entry


def read_entry(args: argparse.Namespace) -> dict[str, Any]:
    if args.file:
        raw = Path(args.file).expanduser().read_text(encoding="utf-8")
    elif args.entry:
        raw = args.entry
    else:
        raw = sys.stdin.read()
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid JSON entry: {exc}") from exc
    if not isinstance(value, dict):
        raise SystemExit("Entry must be a JSON object")
    return validate_entry(value)


def cmd_path(args: argparse.Namespace) -> None:
    print(resolve_path(args.path))


def cmd_init(args: argparse.Namespace) -> None:
    path = resolve_path(args.path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(exist_ok=True)
    print(path)


def cmd_search(args: argparse.Namespace) -> None:
    path = resolve_path(args.path)
    query = " ".join(args.terms).casefold()
    entries = load_entries(path)
    matches = []
    for entry in entries:
        haystack = json.dumps(entry, ensure_ascii=False).casefold()
        if all(term.casefold() in haystack for term in args.terms):
            matches.append(entry)
    if args.json:
        print(json.dumps(matches, ensure_ascii=False, indent=2, sort_keys=True))
        return
    if not matches:
        print(f"No matches in {path} for: {query}")
        return
    for entry in matches:
        print(json.dumps(entry, ensure_ascii=False, sort_keys=True))


def cmd_list(args: argparse.Namespace) -> None:
    path = resolve_path(args.path)
    entries = load_entries(path)
    for entry in entries:
        print(
            f"{entry.get('technology')} {entry.get('version')} | "
            f"{entry.get('topic')} | {entry.get('confidence_level')} | "
            f"{entry.get('official_url')}"
        )


def cmd_upsert(args: argparse.Namespace) -> None:
    path = resolve_path(args.path)
    new_entry = read_entry(args)
    entries = load_entries(path)
    new_key = entry_key(new_entry)
    for index, entry in enumerate(entries):
        if entry_key(entry) == new_key:
            if "date_indexed" not in new_entry and entry.get("date_indexed"):
                new_entry["date_indexed"] = entry["date_indexed"]
            entries[index] = new_entry
            write_entries(path, entries)
            print(f"Updated entry in {path}")
            return
    entries.append(new_entry)
    write_entries(path, entries)
    print(f"Added entry to {path}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", help="Reference Set JSONL path")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("path", help="Print the resolved Reference Set path").set_defaults(
        func=cmd_path
    )
    subparsers.add_parser("init", help="Create the Reference Set file").set_defaults(
        func=cmd_init
    )

    search = subparsers.add_parser("search", help="Search entries by terms")
    search.add_argument("terms", nargs="+")
    search.add_argument("--json", action="store_true", help="Print matches as JSON array")
    search.set_defaults(func=cmd_search)

    subparsers.add_parser("list", help="List entry summaries").set_defaults(func=cmd_list)

    upsert = subparsers.add_parser("upsert", help="Add or update one JSON entry")
    source = upsert.add_mutually_exclusive_group()
    source.add_argument("--entry", help="JSON object")
    source.add_argument("--file", help="File containing one JSON object")
    upsert.set_defaults(func=cmd_upsert)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
