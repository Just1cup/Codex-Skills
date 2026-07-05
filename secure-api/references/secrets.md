# Secrets Management Reference

## Core rules

- Load secrets once at startup from environment or a managed secret store.
- Never hardcode credentials in source, tests, fixtures, client bundles, shell history, logs, or error responses.
- Do not send tokens in query strings. Use `Authorization: Bearer ...` or the vendor's documented secret header.
- Mark or redact secret headers before debug output. Redact `Authorization`, `X-Api-Key`, `Cookie`, `Set-Cookie`, and vendor token headers.
- Store auth tokens in memory unless the platform requires secure OS storage. Never persist API keys in browser storage.
- Add `.env` and local secret files to `.gitignore` before committing.

## Language patterns

Rust: read with `std::env::var` during config initialization. For `reqwest`, call `HeaderValue::set_sensitive(true)` before inserting auth headers.

TypeScript/Node: read with `process.env` on the server only. Do not expose service API keys through frontend bundles or public runtime config.

Python: read with `os.environ` or a typed settings object. Avoid printing exception objects that may include request headers.

Go: read with `os.Getenv` or a config loader at startup. Do not pass secrets through formatted errors returned to HTTP clients.

Shell: pass secrets through environment variables or stdin. Avoid `set -x` around commands that include credentials.

## Logging

Log only a short prefix or key id when traceability is required. Prefer structured fields such as `key_prefix`, `request_id`, and `provider`; never log full credential values.
