# Reference Set Schema

The Reference Set is a project-local JSONL file. Default path:

```text
<repo>/.codex/reference-set/secure-coding.jsonl
```

Each line is one JSON object. Required fields:

```json
{
  "technology": "NestJS",
  "version": "11",
  "official_url": "https://docs.nestjs.com/security/authentication",
  "documentation_section": "Security / Authentication",
  "topic": "Authentication",
  "summary": "NestJS authentication is typically implemented with guards and Passport strategies.",
  "security_recommendations": [
    "Use guards to protect routes.",
    "Validate JWT expiration, issuer, and audience.",
    "Do not store secrets in source code."
  ],
  "implementation_recommendations": [
    "Place authentication logic in a guard or strategy instead of duplicating checks in handlers."
  ],
  "date_indexed": "2026-07-05",
  "last_verification": "2026-07-05",
  "confidence_level": "high"
}
```

## Field Rules

- `technology`: official technology or vendor name.
- `version`: exact detected version when available; use `unknown` only after
  checking manifests and lockfiles.
- `official_url`: canonical official URL, RFC, OWASP, CNCF, or vendor URL.
- `documentation_section`: title or section path from the source.
- `topic`: short topic such as `JWT validation`, `CSRF`, `Webhook signing`,
  `Connection pooling`, or `Pagination`.
- `summary`: concise neutral summary of what the source says.
- `security_recommendations`: list of actionable security guidance.
- `implementation_recommendations`: list of actionable implementation or
  architecture guidance.
- `date_indexed`: date the entry was first stored, in `YYYY-MM-DD`.
- `last_verification`: date the source was last checked, in `YYYY-MM-DD`.
- `confidence_level`: `high`, `medium`, or `low`.

## Duplicate Key

Treat entries as duplicates when all of these match case-insensitively:

- `technology`
- `version`
- `official_url`
- `documentation_section`
- `topic`

Update the existing entry instead of appending a duplicate.

## Confidence

- `high`: official source directly covers the exact version and topic.
- `medium`: official source covers the technology but not the exact project
  version, or community material supplements an official source.
- `low`: source is indirect, version is unknown, or the topic needs
  verification.

## Usage Notes

Before browsing, search by technology, version, topic, and likely terms. If an
entry is complete and fresh for the current task, use it immediately. If it is
partial, browse only for the missing topic and update the same JSONL entry.
