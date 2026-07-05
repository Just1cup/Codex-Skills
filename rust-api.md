# Rust API Reference — reqwest · axum · tokio

## Client setup (reqwest)

```rust
use reqwest::{Client, header};
use std::time::Duration;

pub fn build_client(api_key: &str) -> Client {
    let mut headers = header::HeaderMap::new();
    let mut auth = header::HeaderValue::from_str(&format!("Bearer {}", api_key))
        .expect("invalid api key format");
    auth.set_sensitive(true); // prevents the value from appearing in debug output
    headers.insert(header::AUTHORIZATION, auth);

    Client::builder()
        .default_headers(headers)
        .timeout(Duration::from_secs(10))       // global timeout
        .connect_timeout(Duration::from_secs(5))
        .pool_max_idle_per_host(10)             // connection pooling
        .gzip(true)                              // auto-decompress gzip
        .brotli(true)
        .build()
        .expect("failed to build HTTP client")
}
```

**Key points:**
- Build the `Client` once and reuse it — it manages a connection pool internally.
- `set_sensitive(true)` on auth headers prevents them from appearing in `Debug` output and logs.
- `pool_max_idle_per_host` controls connection reuse — tune to your concurrency cap.

---

## Typed response deserialization

```rust
use serde::Deserialize;

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]  // fail on unexpected fields — catches API changes early
pub struct VtResponse {
    pub data: VtData,
}

#[derive(Debug, Deserialize)]
pub struct VtData {
    pub attributes: VtAttributes,
}

#[derive(Debug, Deserialize)]
pub struct VtAttributes {
    pub last_analysis_stats: AnalysisStats,
    pub country: Option<String>,
    pub asn: Option<u32>,
}

#[derive(Debug, Deserialize)]
pub struct AnalysisStats {
    pub malicious:  u32,
    pub suspicious: u32,
    pub undetected: u32,
    pub harmless:   u32,
}

// Usage — typed, never serde_json::Value in production paths
let vt: VtResponse = response
    .error_for_status()?               // converts 4xx/5xx into Err
    .json::<VtResponse>()
    .await
    .map_err(|e| EnrichError::Parse(e.to_string()))?;
```

---

## Retry with exponential backoff

```rust
use backoff::{ExponentialBackoffBuilder, future::retry};
use std::time::Duration;

async fn get_with_retry(client: &Client, url: &str) -> Result<VtResponse, EnrichError> {
    let backoff = ExponentialBackoffBuilder::new()
        .with_initial_interval(Duration::from_millis(500))
        .with_multiplier(2.0)
        .with_max_interval(Duration::from_secs(30))
        .with_max_elapsed_time(Some(Duration::from_secs(120)))
        .build();

    retry(backoff, || async {
        let resp = client.get(url).send().await
            .map_err(|e| {
                if e.is_timeout() || e.is_connect() {
                    backoff::Error::transient(EnrichError::Network(e.to_string()))
                } else {
                    backoff::Error::permanent(EnrichError::Network(e.to_string()))
                }
            })?;

        match resp.status().as_u16() {
            200..=299 => resp.json::<VtResponse>().await
                .map_err(|e| backoff::Error::permanent(EnrichError::Parse(e.to_string()))),
            429 => Err(backoff::Error::transient(EnrichError::RateLimit)),
            500..=599 => Err(backoff::Error::transient(EnrichError::ServerError(resp.status().as_u16()))),
            status => Err(backoff::Error::permanent(EnrichError::ClientError(status))),
        }
    })
    .await
}
```

---

## Concurrency cap with Semaphore

```rust
use tokio::sync::Semaphore;
use std::sync::Arc;
use futures::future::join_all;

pub async fn enrich_batch(
    client: &Client,
    iocs: &[String],
) -> Vec<Result<VtResponse, EnrichError>> {
    let sem = Arc::new(Semaphore::new(10)); // 10 concurrent requests max

    let tasks: Vec<_> = iocs.iter().map(|ioc| {
        let client = client.clone();
        let ioc = ioc.clone();
        let sem = Arc::clone(&sem);

        tokio::spawn(async move {
            let _permit = sem.acquire().await.unwrap(); // blocks until slot is free
            let url = format!("https://www.virustotal.com/api/v3/ip_addresses/{}", ioc);
            get_with_retry(&client, &url).await
        })
    }).collect();

    join_all(tasks)
        .await
        .into_iter()
        .map(|r| r.unwrap_or_else(|e| Err(EnrichError::TaskPanic(e.to_string()))))
        .collect()
}
```

---

## Axum — secure handler pattern

```rust
use axum::{extract::{State, Json, Path}, http::StatusCode, response::IntoResponse};
use serde::{Deserialize, Serialize};
use validator::Validate;

#[derive(Debug, Deserialize, Validate)]
pub struct EnrichRequest {
    #[validate(ip)]
    pub ip: String,
}

#[derive(Debug, Serialize)]
pub struct EnrichResponse {
    pub request_id: String,
    pub data: EnrichResult,
}

#[derive(Debug, Serialize)]
pub struct ErrorResponse {
    pub request_id: String,
    pub error: String,
}

pub async fn enrich_handler(
    State(state): State<AppState>,
    Json(req): Json<EnrichRequest>,
) -> impl IntoResponse {
    let request_id = uuid::Uuid::new_v4().to_string();

    // validate before touching external services
    if let Err(e) = req.validate() {
        return (StatusCode::BAD_REQUEST, Json(ErrorResponse {
            request_id,
            error: e.to_string(), // validation errors are safe to expose
        })).into_response();
    }

    match state.enricher.enrich(&req.ip).await {
        Ok(data) => (StatusCode::OK, Json(EnrichResponse { request_id, data })).into_response(),
        Err(e) => {
            // log internally with full detail
            tracing::error!(request_id = %request_id, error = %e, ip = %req.ip, "enrichment failed");
            // return generic message externally
            (StatusCode::INTERNAL_SERVER_ERROR, Json(ErrorResponse {
                request_id,
                error: "enrichment temporarily unavailable".into(),
            })).into_response()
        }
    }
}
```

---

## ETag support (server side)

```rust
use axum::http::{HeaderMap, StatusCode};
use sha2::{Sha256, Digest};

pub async fn graph_ips_handler(
    headers: HeaderMap,
    State(state): State<AppState>,
) -> impl IntoResponse {
    let data = state.graph.snapshot_ips().await;
    let etag = format!("{:x}", Sha256::digest(serde_json::to_vec(&data).unwrap()));

    // check if client already has this version
    if let Some(client_etag) = headers.get("If-None-Match") {
        if client_etag.to_str().unwrap_or("") == etag {
            return StatusCode::NOT_MODIFIED.into_response();
        }
    }

    ([("ETag", etag), ("Cache-Control", "no-cache".into())], Json(data)).into_response()
}
```

---

## Crate versions (known good)

```toml
[dependencies]
reqwest  = { version = "0.12", features = ["json", "gzip", "brotli"] }
backoff  = { version = "0.4",  features = ["tokio"] }
tokio    = { version = "1",    features = ["full"] }
axum     = "0.7"
serde    = { version = "1",    features = ["derive"] }
validator = { version = "0.18", features = ["derive"] }
tracing  = "0.1"
uuid     = { version = "1", features = ["v4"] }
sha2     = "0.10"
```
