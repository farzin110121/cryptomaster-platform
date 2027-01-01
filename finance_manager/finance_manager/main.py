import json
import re
import secrets
from contextlib import asynccontextmanager
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field, field_validator
from .config import settings
from .db import init_db, connect, audit
from .market import fetch_prices, utc_now, build_price_consensus
from .portfolio import summarize_positions

@asynccontextmanager
async def lifespan(app):
    init_db()
    yield


app = FastAPI(title="Finance Manager", version="0.1.2",
              description="Read-only personal wealth research API. No trading or transfer capability.",
              lifespan=lifespan)

def authorize(authorization: str | None):
    if not settings.api_token:
        raise HTTPException(503, "API token is not configured; set FM_API_TOKEN")
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Bearer token required")
    supplied = authorization[7:].strip()
    if not supplied or not secrets.compare_digest(supplied, settings.api_token):
        raise HTTPException(401, "Unauthorized")

class PositionInput(BaseModel):
    asset: str = Field(min_length=2, max_length=16)
    quantity: float = Field(gt=0, allow_inf_nan=False)
    cost_basis: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    currency: str = Field(default="USD", min_length=3, max_length=8)

    @field_validator("asset")
    @classmethod
    def normalize_asset(cls, value):
        value = value.strip().upper()
        if not re.fullmatch(r"[A-Z0-9._-]{2,16}", value):
            raise ValueError("Asset must be a ticker or symbol")
        return value

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value):
        value = value.strip().upper()
        if not re.fullmatch(r"[A-Z]{3,8}", value):
            raise ValueError("Currency must be an alphabetic code")
        return value

@app.get("/health")
def health():
    return {"status": "ok", "mode": "read-only research", "version": app.version}

@app.get("/", response_class=HTMLResponse)
def dashboard():
    return """<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>مدیر مالی شخصی</title><style>
    body{font-family:Tahoma,Arial;background:#f4f6f8;color:#18212b;margin:0;padding:32px}
    main{max-width:760px;margin:auto;background:white;padding:28px;border-radius:16px}
    h1{margin-top:0}p{line-height:2}.muted{color:#667085}
    </style><main><h1>مدیر مالی شخصی</h1>
    <p>سامانه پژوهش و پایش دارایی‌ها در حالت فقط‌خواندنی فعال است.</p>
    <p class="muted">این نسخه آزمایشی است و هنوز برای تصمیم‌گیری سرمایه‌گذاری واقعی تأیید نشده است.</p>
    <p><a href="/docs">مستندات API</a> · <a href="/health">وضعیت سرویس</a></p>
    </main></html>"""

@app.post("/market/refresh")
async def refresh_market(authorization: str | None = Header(default=None)):
    authorize(authorization)
    try:
        records = await fetch_prices()
        if not records or any(r.get("quality") != "aggregator_unverified" for r in records):
            raise ValueError("Provider quality metadata missing or unsupported")
        with connect() as conn:
            for r in records:
                conn.execute("""INSERT OR REPLACE INTO observations
                    (asset,provider,price_usd,currency,observed_at,received_at,quality,raw_json)
                    VALUES(?,?,?,?,?,?,?,?)""",
                    (r["asset"], r["provider"], r["price_usd"], r["currency"], r["observed_at"],
                     r["received_at"], r["quality"], json.dumps(r["raw"])))
    except Exception as exc:
        audit("market_refresh_failed", {"error": str(exc)[:300]}, utc_now())
        raise HTTPException(502, "Market provider unavailable or returned invalid data")
    audit("market_refresh", {"assets": [r["asset"] for r in records],
                              "providers": sorted({r["provider"] for r in records}),
                              "quality": "aggregator_unverified"}, utc_now())
    return {"count": len(records), "records": [{k:v for k,v in r.items() if k != "raw"} for r in records]}

@app.get("/market/latest")
def latest_market(authorization: str | None = Header(default=None)):
    authorize(authorization)
    with connect() as conn:
        rows = conn.execute("""SELECT o.* FROM observations o JOIN
            (SELECT asset, provider, MAX(received_at) t FROM observations GROUP BY asset, provider) x
            ON o.asset=x.asset AND o.provider=x.provider AND o.received_at=x.t
            ORDER BY o.asset, o.provider""").fetchall()
    return [dict(r) for r in rows]

@app.post("/portfolio/positions")
def add_position(data: PositionInput, authorization: str | None = Header(default=None)):
    authorize(authorization)
    now = utc_now()
    with connect() as conn:
        cur = conn.execute("""INSERT INTO portfolio_positions(asset,quantity,cost_basis,currency,updated_at)
            VALUES(?,?,?,?,?)""", (data.asset, data.quantity, data.cost_basis, data.currency, now))
        position_id = cur.lastrowid
    audit("portfolio_position_added", {"id": position_id, "asset": data.asset}, now)
    return {"id": position_id, "status": "saved"}

@app.get("/portfolio/summary")
def portfolio_summary(authorization: str | None = Header(default=None)):
    authorize(authorization)
    with connect() as conn:
        positions = [dict(r) for r in conn.execute("SELECT * FROM portfolio_positions ORDER BY asset,currency")]
        observations = [dict(r) for r in conn.execute(
            "SELECT asset,provider,price_usd,currency,observed_at,received_at,quality FROM observations"
        )]
    prices, price_metadata = build_price_consensus(observations)
    return summarize_positions(positions, prices, price_metadata)

@app.get("/audit/recent")
def recent_audit(authorization: str | None = Header(default=None)):
    authorize(authorization)
    with connect() as conn:
        rows = conn.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT 100").fetchall()
    return [dict(r) for r in rows]
