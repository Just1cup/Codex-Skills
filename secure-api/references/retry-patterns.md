# Retry and Backoff Reference

## Required controls

- Set an explicit total timeout and connect timeout for every outbound request.
- Retry only transient failures: network timeouts, 429, and 5xx responses.
- Do not retry most 4xx responses. Fix the request or surface a typed client error.
- Respect `Retry-After` on 429 and 503 when present.
- Use exponential backoff with jitter and a maximum elapsed time.
- Cap concurrency with a semaphore, queue, worker pool, or provider-specific rate limiter.

## Safe defaults

- Timeout: 10 seconds total, 3-5 seconds connect, unless the API documents otherwise.
- Attempts: 3 total attempts for idempotent reads.
- Max delay: 30 seconds.
- Max elapsed time: 60-120 seconds for background jobs, lower for user-facing requests.
- Concurrency: provider documented rate limit divided by at least 2 as a safety factor.

## Idempotency

- Retry GET, HEAD, and other idempotent operations by default.
- For POST/PUT/PATCH, retry only when the API supports idempotency keys or the operation is known to be safe.
- Include an idempotency key for payment, billing, provisioning, and mutation endpoints when the provider supports it.

## Circuit breaker

After repeated failures for one provider, stop sending requests briefly and return a controlled degraded response. Log the provider, request id, failure count, and reopen time.
