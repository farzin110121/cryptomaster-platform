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


def build_price_consensus(observations, *, max_age_hours=24, max_spread_pct=5.0):
    """Build indicative USD prices from each provider's newest fresh observation."""
    from datetime import datetime, timezone
    from statistics import median
    from .quality import assess_observation

    grouped = {}
    rejected = {}
    for row in observations:
        asset = str(row.get("asset") or "").upper()
        if not asset or str(row.get("currency") or "").upper() != "USD":
            continue
        assessment = assess_observation(row, max_age_hours=max_age_hours)
        if not assessment["valid"] or assessment["status"] == "stale":
            rejected.setdefault(asset, []).append(assessment["status"])
            continue
        try:
            price = float(row["price_usd"])
            observed = datetime.fromisoformat(
                str(row["observed_at"]).replace("Z", "+00:00")
            )
            if observed.tzinfo is None:
                observed = observed.replace(tzinfo=timezone.utc)
        except (TypeError, ValueError, KeyError):
            rejected.setdefault(asset, []).append("invalid_observation")
            continue
        if not _valid_price(price):
            rejected.setdefault(asset, []).append("invalid_price")
            continue

        provider = str(row.get("provider") or "unknown")
        previous = grouped.setdefault(asset, {}).get(provider)
        if previous is None or observed > previous[0]:
            grouped[asset][provider] = (observed, price)

    prices = {}
    metadata = {}
    for asset, provider_rows in grouped.items():
        distinct = {provider: item[1] for provider, item in provider_rows.items()}
        values = list(distinct.values())
        center = float(median(values))
        spread = ((max(values) - min(values)) / center * 100.0) if len(values) > 1 and center else 0.0
        if spread > max_spread_pct:
            metadata[asset] = {
                "status": "provider_price_conflict",
                "providers": sorted(distinct),
                "spread_pct": spread,
            }
            continue
        prices[asset] = center
        metadata[asset] = {
            "status": "single_aggregator" if len(values) == 1 else "aggregator_consensus_not_independent",
            "providers": sorted(distinct),
            "spread_pct": spread,
            "provider_observed_at": {
                provider: item[0].isoformat()
                for provider, item in provider_rows.items()
            },
        }
    for asset, reasons in rejected.items():
        metadata.setdefault(asset, {"status": "no_fresh_valid_price", "rejections": reasons})
    return prices, metadata
