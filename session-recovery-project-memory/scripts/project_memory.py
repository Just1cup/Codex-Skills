#!/usr/bin/env python3
"""Initialize and update repository-local Codex project memory."""

from __future__ import annotations

import argparse
import datetime as dt
import subprocess
from pathlib import Path


INDICATORS = (
    ".git",
    "package.json",
    "pyproject.toml",
    "Cargo.toml",
    "go.mod",
    "pom.xml",
    "build.gradle",
    "composer.json",
)

MEMORY_FILES = {
    "project-memory.md": """# Project Memory

## Project Purpose

_Pending: summarize after inspecting the repository._

## Current Milestone

_Pending._

## Active Architecture

_Pending._

## Core Technologies

_Pending._

## Coding Conventions

_Pending._

## Important Constraints

_Pending._
""",
    "architecture.md": """# Architecture

## Overview

_Pending._

## Folder Structure

_Pending._

## Module Responsibilities

_Pending._

## Service Relationships

_Pending._

## Design Principles

_Pending._
""",
    "coding-decisions.md": """# Coding Decisions

Record important decisions in ADR style.
""",
    "pending-work.md": """# Pending Work

## High Priority

## Medium Priority

## Low Priority

## Open Questions
""",
    "session-history.md": """# Session History

Append one entry after every completed Codex session.
""",
}


def git_root(start: Path) -> Path | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=start,
            check=True,
            capture_output=True,
            text=True,
        )
        root = result.stdout.strip()
        return Path(root) if root else None
    except Exception:
        return None


def discover_root(start: Path | None = None) -> Path:
    current = (start or Path.cwd()).resolve()
    git = git_root(current)
    if git:
        return git.resolve()

    for candidate in (current, *current.parents):
        if any((candidate / indicator).exists() for indicator in INDICATORS):
            return candidate
        if any(candidate.glob("*.sln")):
            return candidate
    return current


def memory_dir(repo: Path) -> Path:
    return repo / ".codex"


def init_memory(repo: Path) -> list[Path]:
    root = memory_dir(repo)
    root.mkdir(parents=True, exist_ok=True)
    (root / "references").mkdir(exist_ok=True)
    created: list[Path] = []
    for name, content in MEMORY_FILES.items():
        path = root / name
        if not path.exists():
            path.write_text(content, encoding="utf-8")
            created.append(path)
    return created


def append_session(repo: Path, args: argparse.Namespace) -> Path:
    init_memory(repo)
    path = memory_dir(repo) / "session-history.md"
    today = args.date or dt.date.today().isoformat()
    files = args.files or "None recorded"
    decisions = args.decisions or "None recorded"
    remaining = args.remaining or "None recorded"
    entry = f"""

## {today} - {args.title}

Goal:
{args.goal}

Files modified:
{files}

Summary:
{args.summary}

Important decisions:
{decisions}

Remaining work:
{remaining}
"""
    with path.open("a", encoding="utf-8") as handle:
        handle.write(entry)
    return path


def cmd_root(args: argparse.Namespace) -> None:
    print(discover_root(Path(args.start).resolve() if args.start else None))


def cmd_init(args: argparse.Namespace) -> None:
    repo = discover_root(Path(args.start).resolve() if args.start else None)
    created = init_memory(repo)
    print(memory_dir(repo))
    if created:
        for path in created:
            print(f"created: {path}")
    else:
        print("memory files already exist")


def cmd_append_session(args: argparse.Namespace) -> None:
    repo = discover_root(Path(args.start).resolve() if args.start else None)
    print(append_session(repo, args))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", help="Directory to start repository detection from")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("root", help="Print detected repository root").set_defaults(
        func=cmd_root
    )
    subparsers.add_parser("init", help="Create missing .codex memory files").set_defaults(
        func=cmd_init
    )

    append = subparsers.add_parser("append-session", help="Append session-history entry")
    append.add_argument("--title", required=True)
    append.add_argument("--goal", required=True)
    append.add_argument("--summary", required=True)
    append.add_argument("--files")
    append.add_argument("--decisions")
    append.add_argument("--remaining")
    append.add_argument("--date")
    append.set_defaults(func=cmd_append_session)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
