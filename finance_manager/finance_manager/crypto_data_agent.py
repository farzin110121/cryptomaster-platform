"""Direct exchange crypto quote collector.

Exchange quotes are venue-specific observations, not a consolidated market price.
This module intentionally does not blend venues or emit investment recommendations.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

KRAKEN_URL = "https://api.kraken.com/0/public/Ticker"
COINBASE_URL = "https://api.exchange.coinbase.com/products/{product_id}/ticker"
SYMBOLS = {
    "BTC": ("XBTUSD", "BTC-USD"),
    "ETH": ("ETHUSD", "ETH-USD"),
    "SOL": ("SOLUSD", "SOL-USD"),
}
KRAKEN_RESULT_KEYS = {
    "BTC": ("XBTUSD", "XXBTZUSD", "XBTZUSD"),
    "ETH": ("ETHUSD", "XETHZUSD", "ETHZUSD"),
    "SOL": ("SOLUSD", "SOLZUSD"),
}


class ExchangeQuote(BaseModel):
    model_config = ConfigDict(extra="forbid")

    asset: str = Field(min_length=2, max_length=12)
    venue: str = Field(min_length=2, max_length=40)
    instrument: str = Field(min_length=3, max_length=24)
    quote_currency: str = "USD"
    last_price: float = Field(gt=0, allow_inf_nan=False)
    observed_at: datetime
    retrieved_at: datetime
    source_url: str

    @field_validator("source_url")
    @classmethod
    def validate_source_url(cls, value: str) -> str:
        parsed = urlparse(value)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("source_url must be an absolute HTTPS URL")
        return value

    @model_validator(mode="after")
    def validate_timestamps(self):
        for value in (self.observed_at, self.retrieved_at):
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError("quote timestamps must be timezone-aware")
        if self.observed_at > self.retrieved_at:
            raise ValueError("observation cannot be later than retrieval")
        return self


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _positive_number(value: Any) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValueError("exchange returned a non-numeric price")
    if result <= 0 or not math_is_finite(result):
        raise ValueError("exchange returned a non-finite or non-positive price")
    return result


def math_is_finite(value: float) -> bool:
    return value == value and value not in (float("inf"), float("-inf"))


async def _kraken_quotes(client: httpx.AsyncClient) -> list[ExchangeQuote]:
    retrieved = _utcnow()
    response = await client.get(
        KRAKEN_URL, params={"pair": ",".join(v[0] for v in SYMBOLS.values())}
    )
    response.raise_for_status()
    payload = response.json()
    if payload.get("error"):
        raise ValueError("Kraken API returned an error")
    result = payload.get("result") or {}
    quotes = []
    for asset, (pair, _) in SYMBOLS.items():
        aliases = KRAKEN_RESULT_KEYS[asset]
        key = next((candidate for candidate in aliases if candidate in result), None)
        if key is None:
            continue
        row = result[key]
        quotes.append(ExchangeQuote(
            asset=asset,
            venue="kraken",
            instrument=pair,
            last_price=_positive_number((row.get("c") or [None])[0]),
            observed_at=retrieved,
            retrieved_at=retrieved,
            source_url=KRAKEN_URL,
        ))
    if not quotes:
        raise ValueError("Kraken returned no supported instruments")
    return quotes


async def _coinbase_quotes(client: httpx.AsyncClient) -> list[ExchangeQuote]:
    async def one(asset: str, product: str) -> ExchangeQuote:
        url = COINBASE_URL.format(product_id=product)
        retrieved = _utcnow()
        response = await client.get(url)
        response.raise_for_status()
        payload = response.json()
        return ExchangeQuote(
            asset=asset,
            venue="coinbase",
            instrument=product,
            last_price=_positive_number(payload.get("price")),
            observed_at=retrieved,
            retrieved_at=retrieved,
            source_url=url,
        )

    outcomes = await asyncio.gather(
        *(one(asset, product) for asset, (_, product) in SYMBOLS.items()),
        return_exceptions=True,
    )
    quotes = [item for item in outcomes if isinstance(item, ExchangeQuote)]
    if not quotes:
        errors = [type(item).__name__ for item in outcomes if isinstance(item, Exception)]
        raise RuntimeError("Coinbase returned no supported instruments: " + ",".join(errors))
    return quotes


async def collect_exchange_quotes(*, timeout_seconds: float = 12.0) -> dict[str, Any]:
    """Collect direct venue quotes; partial venue failure is explicit in the result."""
    if not 1 <= timeout_seconds <= 60:
        raise ValueError("timeout_seconds must be between 1 and 60")
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(timeout_seconds, connect=min(5.0, timeout_seconds)),
        headers={"User-Agent": "FinanceManager/0.1"},
    ) as client:
        outcomes = await asyncio.gather(
            _kraken_quotes(client), _coinbase_quotes(client), return_exceptions=True
        )
    quotes: list[ExchangeQuote] = []
    errors: dict[str, str] = {}
    for venue, outcome in zip(("kraken", "coinbase"), outcomes):
        if isinstance(outcome, Exception):
            errors[venue] = type(outcome).__name__
        else:
            quotes.extend(outcome)
    return {
        "status": "PARTIAL" if errors else "COMPLETE",
        "quotes": quotes,
        "venue_errors": errors,
        "limitations": [
            "Each quote is specific to one exchange and USD instrument.",
            "REST retrieval time is used as observation time; the endpoints do not provide a trade timestamp.",
            "No cross-venue consensus, FX conversion, or investment recommendation is produced.",
            "Deployment-region reachability and terms must be verified before live activation.",
        ],
    }
