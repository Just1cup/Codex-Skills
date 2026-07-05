# Python API Reference - httpx and FastAPI

## httpx client setup

```python
import os
import httpx

API_KEY = os.environ["VT_API_KEY"]

client = httpx.AsyncClient(
    base_url="https://www.virustotal.com/api/v3",
    headers={"x-apikey": API_KEY},
    timeout=httpx.Timeout(10.0, connect=5.0),
    limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
)
```

Reuse the client for the application lifetime so connection pooling works. Close it during shutdown.

## Validated responses

```python
from pydantic import BaseModel, ConfigDict

class AnalysisStats(BaseModel):
    malicious: int
    suspicious: int
    undetected: int
    harmless: int

class Attributes(BaseModel):
    last_analysis_stats: AnalysisStats
    country: str | None = None
    asn: int | None = None

class VtData(BaseModel):
    attributes: Attributes

class VtResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    data: VtData
```

Parse external JSON into models before trusting fields.

## FastAPI handler pattern

```python
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from uuid import uuid4

class EnrichRequest(BaseModel):
    ip: str = Field(pattern=r"^[0-9a-fA-F:.]+$")

app = FastAPI()

@app.post("/enrich")
async def enrich(req: EnrichRequest, request: Request):
    request_id = request.headers.get("x-request-id", str(uuid4()))
    try:
        return {"request_id": request_id, "data": await lookup_ip(req.ip)}
    except Exception:
        request.app.logger.exception("enrichment failed", extra={"request_id": request_id})
        raise HTTPException(status_code=503, detail={"request_id": request_id, "error": "Enrichment temporarily unavailable"})
```

Return generic client errors for internal failures and use `request_id` for support correlation.
