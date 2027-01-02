import asyncio
from datetime import datetime, timezone

import pytest

from finance_manager import crypto_data_agent as agent


class Response:
    def __init__(self, payload):
        self.payload = payload
    def raise_for_status(self):
        return None
    def json(self):
        return self.payload


class FakeClient:
    async def get(self, url, params=None):
        if "kraken" in url:
            return Response({"error": [], "result": {
                "XBTUSD": {"c": ["42000", "1"]},
                "ETHUSD": {"c": ["2200", "1"]},
                "SOLUSD": {"c": ["100", "1"]},
            }})
        product = url.rsplit("/", 2)[-2]
        prices = {"BTC-USD": "42001", "ETH-USD": "2201", "SOL-USD": "101"}
        return Response({"price": prices[product]})


def test_positive_number_rejects_bad_values():
    for value in (None, "bad", "NaN", "Infinity", 0, -1):
        with pytest.raises(ValueError):
            agent._positive_number(value)


def test_kraken_normalizes_exchange_quotes():
    quotes = asyncio.run(agent._kraken_quotes(FakeClient()))
    assert {q.asset for q in quotes} == {"BTC", "ETH", "SOL"}
    assert all(q.venue == "kraken" and q.quote_currency == "USD" for q in quotes)
    assert all(q.source_url == agent.KRAKEN_URL for q in quotes)


def test_coinbase_normalizes_exchange_quotes():
    quotes = asyncio.run(agent._coinbase_quotes(FakeClient()))
    assert {q.asset for q in quotes} == {"BTC", "ETH", "SOL"}
    assert all(q.venue == "coinbase" for q in quotes)
    assert all(q.observed_at.tzinfo is not None for q in quotes)


def test_collection_reports_partial_failure(monkeypatch):
    async def kraken(_client):
        raise TimeoutError()
    async def coinbase(_client):
        return [agent.ExchangeQuote(
            asset="BTC", venue="coinbase", instrument="BTC-USD",
            last_price=42000, observed_at=datetime.now(timezone.utc),
            retrieved_at=datetime.now(timezone.utc),
            source_url="https://api.exchange.coinbase.com/products/BTC-USD/ticker",
        )]
    class ClientContext:
        async def __aenter__(self):
            return self
        async def __aexit__(self, *args):
            return False
    monkeypatch.setattr(agent.httpx, "AsyncClient", lambda **kwargs: ClientContext())
    monkeypatch.setattr(agent, "_kraken_quotes", kraken)
    monkeypatch.setattr(agent, "_coinbase_quotes", coinbase)
    result = asyncio.run(agent.collect_exchange_quotes())
    assert result["status"] == "PARTIAL"
    assert result["venue_errors"] == {"kraken": "TimeoutError"}
    assert len(result["quotes"]) == 1


def test_timeout_bounds_are_enforced():
    with pytest.raises(ValueError):
        asyncio.run(agent.collect_exchange_quotes(timeout_seconds=0.1))
def test_quote_rejects_naive_or_future_observation_timestamp():
    now = datetime.now(timezone.utc)
    base = dict(
        asset="BTC", venue="coinbase", instrument="BTC-USD",
        last_price=42000, retrieved_at=now,
        source_url="https://api.exchange.coinbase.com/products/BTC-USD/ticker",
    )
    with pytest.raises(ValueError):
        agent.ExchangeQuote(**base, observed_at=datetime.now())
    with pytest.raises(ValueError):
        agent.ExchangeQuote(**base, observed_at=now.replace(year=now.year + 1))


def test_quote_rejects_non_https_source():
    now = datetime.now(timezone.utc)
    with pytest.raises(ValueError):
        agent.ExchangeQuote(
            asset="BTC", venue="coinbase", instrument="BTC-USD",
            last_price=42000, observed_at=now, retrieved_at=now,
            source_url="http://example.com/ticker",
        )


def test_kraken_supports_documented_result_aliases():
    class AliasClient:
        async def get(self, url, params=None):
            return Response({"error": [], "result": {
                "XXBTZUSD": {"c": ["42000", "1"]},
                "XETHZUSD": {"c": ["2200", "1"]},
                "SOLZUSD": {"c": ["100", "1"]},
            }})
    quotes = asyncio.run(agent._kraken_quotes(AliasClient()))
    assert {q.asset for q in quotes} == {"BTC", "ETH", "SOL"}
