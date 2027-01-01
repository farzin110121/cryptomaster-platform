import asyncio

from finance_manager.market import _fetch_coinlore, _fetch_coinpaprika


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class FakeClient:
    def __init__(self, responses):
        self.responses = responses
        self.calls = []

    async def get(self, url, params=None):
        self.calls.append((url, params))
        key = "coinlore" if "coinlore" in url else url.rsplit("/", 1)[-1]
        return FakeResponse(self.responses[key])


def test_coinlore_normalizes_prices_and_timestamps():
    client = FakeClient({
        "coinlore": {
            "data": {
                "bitcoin": {"id": "90", "prices": {"USD": "50000"}},
                "ethereum": {"id": "80", "prices": {"USD": "2500"}},
                "solana": {"id": "48543", "prices": {"USD": "100"}},
            },
            "meta": {"synced_at": "2027-01-01T00:00:00Z"},
        }
    })
    records = asyncio.run(_fetch_coinlore(client))
    assert {r["asset"] for r in records} == {"BTC", "ETH", "SOL"}
    assert all(r["provider"] == "coinlore" for r in records)
    assert all(r["quality"] == "aggregator_unverified" for r in records)
    assert next(r for r in records if r["asset"] == "BTC")["price_usd"] == 50000


def test_coinlore_skips_invalid_prices_but_fails_if_none_valid():
    client = FakeClient({
        "coinlore": {
            "data": {"bitcoin": {"prices": {"USD": "NaN"}}},
            "meta": {"synced_at": "2027-01-01T00:00:00Z"},
        }
    })
    try:
        asyncio.run(_fetch_coinlore(client))
    except ValueError as exc:
        assert "no valid" in str(exc)
    else:
        raise AssertionError("Invalid-only provider response must fail")


def test_coinpaprika_marks_source_as_aggregator_unverified():
    client = FakeClient({
        "btc-bitcoin": {
            "id": "btc-bitcoin",
            "last_updated": "2027-01-01T00:00:00Z",
            "quotes": {"USD": {"price": 50000}},
        },
        "eth-ethereum": {
            "id": "eth-ethereum",
            "last_updated": "2027-01-01T00:00:00Z",
            "quotes": {"USD": {"price": 2500}},
        },
        "sol-solana": {
            "id": "sol-solana",
            "last_updated": "2027-01-01T00:00:00Z",
            "quotes": {"USD": {"price": 100}},
        },
    })
    records = asyncio.run(_fetch_coinpaprika(client))
    assert len(records) == 3
    assert {r["provider"] for r in records} == {"coinpaprika"}
    assert all(r["quality"] == "aggregator_unverified" for r in records)


def test_consensus_marks_aggregators_as_non_independent():
    from datetime import datetime, timezone
    from finance_manager.market import build_price_consensus

    timestamp = datetime.now(timezone.utc).isoformat()
    rows = [
        {"asset": "BTC", "provider": "coinpaprika", "price_usd": 100.0,
         "currency": "USD", "observed_at": timestamp, "quality": "aggregator_unverified"},
        {"asset": "BTC", "provider": "coinlore", "price_usd": 102.0,
         "currency": "USD", "observed_at": timestamp, "quality": "aggregator_unverified"},
    ]
    prices, metadata = build_price_consensus(rows)
    assert prices["BTC"] == 101.0
    assert metadata["BTC"]["status"] == "aggregator_consensus_not_independent"
    assert metadata["BTC"]["spread_pct"] < 5


def test_consensus_rejects_conflicting_provider_prices():
    from datetime import datetime, timezone
    from finance_manager.market import build_price_consensus

    timestamp = datetime.now(timezone.utc).isoformat()
    rows = [
        {"asset": "BTC", "provider": "one", "price_usd": 100.0,
         "currency": "USD", "observed_at": timestamp},
        {"asset": "BTC", "provider": "two", "price_usd": 120.0,
         "currency": "USD", "observed_at": timestamp},
    ]
    prices, metadata = build_price_consensus(rows)
    assert "BTC" not in prices
    assert metadata["BTC"]["status"] == "provider_price_conflict"


def test_consensus_rejects_stale_prices():
    from finance_manager.market import build_price_consensus

    rows = [
        {"asset": "BTC", "provider": "one", "price_usd": 100.0,
         "currency": "USD", "observed_at": "2020-01-01T00:00:00Z"},
    ]
    prices, metadata = build_price_consensus(rows)
    assert "BTC" not in prices
    assert metadata["BTC"]["status"] == "no_fresh_valid_price"


def test_consensus_uses_latest_observation_per_provider():
    from datetime import datetime, timezone
    from finance_manager.market import build_price_consensus

    older = "2026-12-31T10:00:00+00:00"
    newer = datetime.now(timezone.utc).isoformat()
    rows = [
        {"asset": "BTC", "provider": "coinpaprika", "price_usd": 80.0,
         "currency": "USD", "observed_at": older},
        {"asset": "BTC", "provider": "coinpaprika", "price_usd": 100.0,
         "currency": "USD", "observed_at": newer},
        {"asset": "BTC", "provider": "coinlore", "price_usd": 102.0,
         "currency": "USD", "observed_at": newer},
    ]
    prices, metadata = build_price_consensus(rows)
    assert prices["BTC"] == 101.0
    assert metadata["BTC"]["providers"] == ["coinlore", "coinpaprika"]
