from datetime import datetime, timezone
import httpx

ASSETS = {"BTC": "btc-bitcoin", "ETH": "eth-ethereum", "SOL": "sol-solana"}
BASE_URL = "https://api.coinpaprika.com/v1/tickers/"

def utc_now():
    return datetime.now(timezone.utc).isoformat()

async def fetch_prices():
    received_at = utc_now()
    results = []
    async with httpx.AsyncClient(timeout=15, headers={"User-Agent": "FinanceManager/0.1"}) as client:
        for symbol, coin_id in ASSETS.items():
            response = await client.get(BASE_URL + coin_id)
            response.raise_for_status()
            payload = response.json()
            quotes = payload.get("quotes") or {}
            usd = quotes.get("USD") or {}
            price = usd.get("price")
            if not isinstance(price, (int, float)) or price <= 0:
                raise ValueError(f"Invalid price returned for {symbol}")
            results.append({
                "asset": symbol, "provider": "coinpaprika",
                "price_usd": float(price), "currency": "USD",
                "observed_at": payload.get("last_updated") or received_at,
                "received_at": received_at, "quality": "aggregator_unverified",
                "raw": {"id": payload.get("id"), "rank": payload.get("rank"),
                        "market_cap": usd.get("market_cap"), "volume_24h": usd.get("volume_24h")}
            })
    return results
