# Project Memory Files

Use these files as the persistent repository knowledge base. Create missing
files automatically, but do not regenerate existing files from scratch.

## Directory

```text
<repo>/.codex/
├── project-memory.md
├── architecture.md
├── coding-decisions.md
├── session-history.md
├── pending-work.md
└── references/
```

## project-memory.md

Maintain a concise project overview:

- Project purpose.
- Current milestone.
- Active architecture.
- Core technologies.
- Coding conventions.
- Important constraints.

Update only sections affected by the current session.

## architecture.md

Maintain:

- Architecture diagrams in Markdown.
- Folder structure.
- Module responsibilities.
- Service relationships.
- Design principles.

Verify claims against the current repository before writing them.

## coding-decisions.md

Record important engineering decisions in ADR style:

```text
## YYYY-MM-DD - Decision title

Context:

Decision:

Justification:

Alternatives considered:

Consequences:
```

Do not record small implementation choices unless they affect architecture,
dependencies, security, performance, compatibility, or long-term maintenance.

## pending-work.md

Maintain TODOs, bugs, refactors, technical debt, and planned features grouped
by priority:

```text
## High Priority

## Medium Priority

## Low Priority

## Open Questions
```

Remove or mark items obsolete only after validating against current repo state.

## session-history.md

Append one entry after every completed session:

```text
## YYYY-MM-DD - Session title

Goal:

Files modified:

Summary:

Important decisions:

Remaining work:
```

Always append. Never overwrite previous entries.

## Cross-Validation

Before storing new information, verify it matches:

- Current repository state.
- Existing architecture.
- Current implementation.

If the evidence is missing, label the item as an open question instead of a
fact.
