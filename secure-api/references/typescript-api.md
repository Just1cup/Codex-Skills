# TypeScript/JavaScript API Reference — fetch · axios · zod

## Validated API client

```typescript
import { z } from "zod";

// Schema first — defines the contract, validates the response
const VtStatsSchema = z.object({
  malicious:  z.number(),
  suspicious: z.number(),
  undetected: z.number(),
  harmless:   z.number(),
});

const VtResponseSchema = z.object({
  data: z.object({
    attributes: z.object({
      last_analysis_stats: VtStatsSchema,
      country: z.string().optional(),
      asn:     z.number().optional(),
    }),
  }),
});

type VtResponse = z.infer<typeof VtResponseSchema>;

class VtClient {
  private readonly key: string;
  private readonly baseUrl = "https://www.virustotal.com/api/v3";

  constructor() {
    const key = process.env.VT_API_KEY;
    if (!key) throw new Error("VT_API_KEY env var is required");
    this.key = key;
  }

  async lookupIp(ip: string): Promise<VtResponse> {
    const res = await fetchWithRetry(`${this.baseUrl}/ip_addresses/${ip}`, {
      headers: { "x-apikey": this.key },
    });

    const raw = await res.json();
    return VtResponseSchema.parse(raw); // throws ZodError if shape is wrong
  }
}
```

---

## fetchWithRetry — timeout + exponential backoff

```typescript
interface RetryOptions {
  maxAttempts?: number;
  initialDelayMs?: number;
  maxDelayMs?: number;
  timeoutMs?: number;
}

async function fetchWithRetry(
  url: string,
  init: RequestInit = {},
  opts: RetryOptions = {},
): Promise<Response> {
  const {
    maxAttempts  = 3,
    initialDelayMs = 500,
    maxDelayMs   = 30_000,
    timeoutMs    = 10_000,
  } = opts;

  let delay = initialDelayMs;

  for (let attempt = 1; attempt <= maxAttempts; attempt++) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const res = await fetch(url, { ...init, signal: controller.signal });

      if (res.status === 429) {
        const retryAfter = res.headers.get("Retry-After");
        const waitMs = retryAfter ? parseInt(retryAfter) * 1000 : delay;
        await sleep(Math.min(waitMs, maxDelayMs));
        delay = Math.min(delay * 2, maxDelayMs);
        continue;
      }

      if (res.status >= 500 && attempt < maxAttempts) {
        await sleep(delay);
        delay = Math.min(delay * 2, maxDelayMs);
        continue;
      }

      if (!res.ok) throw new ApiError(res.status, `Request failed: ${res.statusText}`);
      return res;

    } catch (err) {
      if (err instanceof ApiError) throw err; // don't retry client errors
      if (attempt === maxAttempts) throw err;
      await sleep(delay);
      delay = Math.min(delay * 2, maxDelayMs);
    } finally {
      clearTimeout(timer);
    }
  }

  throw new Error("unreachable");
}

const sleep = (ms: number) => new Promise(r => setTimeout(r, ms));

class ApiError extends Error {
  constructor(public readonly status: number, message: string) {
    super(message);
  }
}
```

---

## Concurrency cap with Semaphore

```typescript
class Semaphore {
  private queue: (() => void)[] = [];
  private active = 0;

  constructor(private readonly limit: number) {}

  async use<T>(fn: () => Promise<T>): Promise<T> {
    await this.acquire();
    try {
      return await fn();
    } finally {
      this.release();
    }
  }

  private acquire(): Promise<void> {
    if (this.active < this.limit) {
      this.active++;
      return Promise.resolve();
    }
    return new Promise(resolve => this.queue.push(() => { this.active++; resolve(); }));
  }

  private release(): void {
    this.active--;
    this.queue.shift()?.();
  }
}

// Usage
const sem = new Semaphore(10);

async function enrichBatch(ips: string[]): Promise<VtResponse[]> {
  return Promise.all(ips.map(ip => sem.use(() => vtClient.lookupIp(ip))));
}
```

---

## IndexedDB cache (browser)

```typescript
import { openDB, DBSchema, IDBPDatabase } from "idb";

interface CacheDB extends DBSchema {
  "graph-snapshots": {
    key: string;
    value: { data: unknown; etag: string; cachedAt: number };
  };
  "node-positions": {
    key: string;
    value: { x: number; y: number; savedAt: number };
  };
  "ioc-details": {
    key: string;
    value: { data: unknown; cachedAt: number };
  };
}

async function openCache(): Promise<IDBPDatabase<CacheDB>> {
  return openDB<CacheDB>("ioc-graph", 1, {
    upgrade(db) {
      db.createObjectStore("graph-snapshots");
      db.createObjectStore("node-positions");
      db.createObjectStore("ioc-details");
    },
  });
}

// Stale-while-revalidate
async function getSnapshot(
  key: "ips" | "domains" | "hashes" | "urls",
  fetcher: (etag?: string) => Promise<{ data: unknown; etag: string } | null>,
): Promise<unknown> {
  const db = await openCache();
  const cached = await db.get("graph-snapshots", key);

  if (cached) {
    // return stale data immediately, revalidate in background
    fetcher(cached.etag).then(async fresh => {
      if (fresh) {
        await db.put("graph-snapshots", { ...fresh, cachedAt: Date.now() }, key);
        // notify UI: dispatchEvent(new CustomEvent("graph-updated", { detail: { key } }))
      }
    });
    return cached.data;
  }

  // cold start — must wait
  const fresh = await fetcher();
  if (fresh) {
    await db.put("graph-snapshots", { ...fresh, cachedAt: Date.now() }, key);
    return fresh.data;
  }

  return null;
}
```

---

## Secure error handling (Express/Next.js)

```typescript
import { Request, Response, NextFunction } from "express";

// Never expose internal errors to clients
function errorHandler(err: unknown, req: Request, res: Response, next: NextFunction) {
  const requestId = req.headers["x-request-id"] as string ?? crypto.randomUUID();

  // log full error internally
  console.error({ requestId, err, path: req.path, method: req.method }, "request error");

  if (err instanceof ZodError) {
    return res.status(400).json({ requestId, error: "Invalid request", details: err.flatten() });
  }

  if (err instanceof ApiError && err.status < 500) {
    return res.status(err.status).json({ requestId, error: err.message });
  }

  // 500 — never expose internals
  return res.status(500).json({ requestId, error: "Internal server error" });
}
```

---

## Environment variable handling

```typescript
// config.ts — load once, fail fast, typed
function requireEnv(key: string): string {
  const value = process.env[key];
  if (!value) throw new Error(`Missing required env var: ${key}`);
  return value;
}

export const config = {
  vtApiKey:      requireEnv("VT_API_KEY"),
  abuseIpDbKey:  requireEnv("ABUSEIPDB_API_KEY"),
  shodanKey:     requireEnv("SHODAN_API_KEY"),
  nodeEnv:       process.env.NODE_ENV ?? "development",
} as const;

// Never export individual keys — import `config` and use config.vtApiKey
```
