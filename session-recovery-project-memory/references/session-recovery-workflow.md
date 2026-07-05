# Session Recovery Workflow

Use this reference for detailed local Codex session recovery.

## Local Storage

Search these sources, but only use entries that match the detected repository:

- `~/.codex/memories/MEMORY.md`
- `~/.codex/memories/memory_summary.md`
- `~/.codex/memories/rollout_summaries/*.md`
- `~/.codex/session_index.jsonl`
- `~/.codex/history.jsonl`
- `~/.codex/sessions/**/*.jsonl`
- `~/.codex/archived_sessions/**/*.jsonl`

Raw session JSONL files and archived sessions can be fresher than
`session_index.jsonl`. Prefer raw mtime when identifying the latest relevant
session.

## Filtering

Consider a session relevant only when the transcript, memory summary, or
metadata contains the exact repository root, a verified cwd inside the repo, or
clear project-specific evidence confirmed by current repository state.

Never recover unrelated contexts based only on a similar project name.

## Candidate Fields

Collect:

- Session name.
- Session ID.
- Creation date.
- Last activity.
- Number of interactions.
- Files modified.
- Branch.
- Session status.
- Repository path.
- Concise preview.

Sort by:

1. Most recent last activity.
2. Highest interaction count.
3. Most complete status.

## Recommendation Display

For the recommended session, display:

- Session name.
- Last activity.
- Files modified.
- Brief summary.
- Current status.

For additional recent sessions, display:

- Name.
- Date.
- Repository.
- Branch.
- Number of interactions.
- Conversation preview.
- Brief description.

Ask exactly:

```text
Which session would you like me to summarize and restore?
```

Accept a session number, session name, or session ID.

## Preview Rules

Generate concise previews only. Include:

- Primary objective.
- Major features.
- Bugs fixed.
- Architecture changes.
- Remaining work.

Never expose the full conversation.

## Command Detection

After a session is selected, detect supported commands from the installed Codex
CLI before instructing the user.

Safe detection examples:

```bash
codex --help
codex resume --help
codex history --help
```

Only present commands that are actually shown by local help output or verified
local documentation. If no supported resume command is found, say that direct
CLI resume was not detected and continue by summarizing/recovering from local
session files.

Do not invent commands such as `codex restore`, `codex session open`, or any
other unsupported syntax.

## Summary Recovery

When the summary or transcript evidence is available, recover:

- Current milestone and project goals.
- Architecture and design decisions.
- Folder structure and patterns.
- Files created, modified, and removed.
- APIs added.
- Database changes.
- Authentication, authorization, validation, secrets, and infrastructure work.
- Libraries introduced.
- Dependencies removed.
- Refactors.
- Performance improvements.
- TODOs, known bugs, planned refactors, open questions, and next tasks.

## Multiple Sessions

If the user selects multiple sessions:

- Merge summaries chronologically.
- Highlight conflicting decisions.
- Resolve conflicts by this priority:
  1. Current repository state.
  2. Explicit user instructions.
  3. Most recent session.
  4. Existing project memory.
  5. Older sessions.
