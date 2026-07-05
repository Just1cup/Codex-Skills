# Validation Reference

## Inbound requests

- Validate all path params, query params, headers, and JSON bodies before use.
- Reject unknown fields for production API contracts when the framework supports strict schemas.
- Validate size limits before parsing large bodies or forwarding data to another service.
- Sanitize values before interpolation into SQL, shell commands, log lines, file paths, and URLs.

## External API responses

- Treat every external response as untrusted until it is decoded into a typed schema.
- Prefer Rust `serde` structs, TypeScript `zod`, Python `pydantic`, and Go structs with explicit validation.
- Avoid raw `serde_json::Value`, `any`, untyped `dict`, or `map[string]any` in production paths except at narrow parsing boundaries.
- Fail closed on missing or malformed required fields. Do not silently coerce absent security fields into safe-looking defaults.

## URL and SSRF checks

- Do not fetch user-supplied URLs without allowlisting scheme, host, and destination network ranges.
- Reject internal IP ranges, link-local addresses, metadata endpoints, and redirects to disallowed hosts unless explicitly required and guarded.
