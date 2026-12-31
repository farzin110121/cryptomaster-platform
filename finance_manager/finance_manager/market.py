from datetime import datetime, timezone
import asyncio
import math

import httpx

ASSETS = {
    "BTC": {"coinpaprika": "btc-bitcoin", "coinlore": "bitcoin"},
    "ETH": {"coinpaprika": "eth-ethereum", "coinlore": "ethereum"},
    "SOL": {"coinpaprika": "sol-solana", "coinlore": "solana"},
}
COINPAPRIKA_URL = "https://api.coinpaprika.com/v1/tickers/"
COINLORE_URL = "https://api.coinlore.net/api/v2/price/"


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def _valid_price(value):
    return isinstance(value, (int, float)) and math.isfinite(float(value)) and float(value) > 0


async def _fetch_coinpaprika(client):
    received_at = utc_now()
    results = []
    for symbol, ids in ASSETS.items():
        response = await client.get(COINPAPRIKA_URL + ids["coinpaprika"])
        response.raise_for_status()
        payload = response.json()
        usd = (payload.get("quotes") or {}).get("USD") or {}
        price = usd.get("price")
        if not _valid_price(price):
            raise ValueError(f"CoinPaprika returned an invalid price for {symbol}")
        results.append({
            "asset": symbol,
            "provider": "coinpaprika",
            "price_usd": float(price),
            "currency": "USD",
            "observed_at": payload.get("last_updated") or received_at,
            "received_at": received_at,
            "quality": "aggregator_unverified",
            "raw": {
                "id": payload.get("id"),
                "rank": payload.get("rank"),
                "market_cap": usd.get("market_cap"),
                "volume_24h": usd.get("volume_24h"),
            },
        })
    return results


async def _fetch_coinlore(client):
    received_at = utc_now()
    symbols = ",".join(ids["coinlore"] for ids in ASSETS.values())
    response = await client.get(COINLORE_URL, params={"ids": symbols, "vs": "usd", "include": "market_cap,volume_24h,change_24h"})
    response.raise_for_status()
    payload = response.json()
    data = payload.get("data") or {}
    meta = payload.get("meta") or {}
    observed_at = meta.get("synced_at") or received_at
    results = []
    for symbol, ids in ASSETS.items():
        item = data.get(ids["coinlore"]) or {}
        price = ((item.get("prices") or {}).get("USD"))
        try:
            numeric_price = float(price)
        except (TypeError, ValueError):
            numeric_price = float("nan")
        if not _valid_price(numeric_price):
            continue
        results.append({
            "asset": symbol,
            "provider": "coinlore",
            "price_usd": numeric_price,
            "currency": "USD",
            "observed_at": observed_at,
            "received_at": received_at,
            "quality": "aggregator_unverified",
            "raw": {
                "coin_id": item.get("id"),
                "market_cap": item.get("market_cap"),
                "volume_24h": item.get("volume_24h"),
                "change_24h": item.get("percent_change_24h"),
            },
        })
    if not results:
        raise ValueError("CoinLore returned no valid requested asset prices")
    return results


async def fetch_prices():
    """Fetch crypto prices from two aggregators; neither is treated as primary exchange data."""
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(15.0, connect=8.0),
        headers={"User-Agent": "FinanceManager/0.2"},
    ) as client:
        outcomes = await asyncio.gather(
            _fetch_coinpaprika(client),
            _fetch_coinlore(client),
            return_exceptions=True,
        )
    records = []
    errors = []
    for provider, outcome in zip(("coinpaprika", "coinlore"), outcomes):
        if isinstance(outcome, Exception):
            errors.append(f"{provider}:{type(outcome).__name__}")
        else:
            records.extend(outcome)
    if not records:
        raise RuntimeError("All crypto market providers failed: " + ",".join(errors))
    return records
