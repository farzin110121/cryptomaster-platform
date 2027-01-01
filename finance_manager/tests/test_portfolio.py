from finance_manager.portfolio import summarize_positions
import pytest

def test_weights_and_coverage():
    result = summarize_positions(
        [{"asset":"BTC","quantity":2},{"asset":"ETH","quantity":1}],
        {"BTC":100,"ETH":50})
    assert result["total_valued_usd"] == 250
    assert result["coverage"] == 1
    assert result["positions"][0]["weight"] == pytest.approx(0.8)

def test_missing_price_is_not_fabricated():
    result = summarize_positions([{"asset":"BTC","quantity":1},{"asset":"XYZ","quantity":3}],
                                 {"BTC":10})
    assert result["total_valued_usd"] == 10
    assert result["coverage"] == 0.5
    assert result["positions"][1]["price_available"] is False
    assert result["positions"][1]["weight"] is None
    assert result["warning"] is not None

@pytest.mark.parametrize("quantity", [0, -1, float("nan"), float("inf")])
def test_invalid_quantity_rejected(quantity):
    with pytest.raises(ValueError):
        summarize_positions([{"asset":"BTC","quantity":quantity}], {"BTC":10})

def test_invalid_price_rejected():
    with pytest.raises(ValueError):
        summarize_positions([{"asset":"BTC","quantity":1}], {"BTC":float("nan")})


def test_non_usd_position_is_not_valued_with_usd_price():
    result = summarize_positions(
        [{"asset": "GOLD", "quantity": 2, "currency": "IRR"}],
        {"GOLD": 100},
    )
    position = result["positions"][0]
    assert position["value_usd"] is None
    assert position["weight"] is None
    assert position["valuation_issue"] == "currency_conversion_unavailable"
    assert result["coverage"] == 0


def test_same_asset_in_different_currencies_is_not_combined():
    result = summarize_positions(
        [
            {"asset": "GOLD", "quantity": 2, "currency": "USD"},
            {"asset": "GOLD", "quantity": 500, "currency": "IRR"},
        ],
        {"GOLD": 100},
    )
    assert len(result["positions"]) == 2
    usd, irr = result["positions"]
    assert usd["currency"] == "USD"
    assert usd["quantity"] == 2
    assert usd["value_usd"] == 200
    assert irr["currency"] == "IRR"
    assert irr["quantity"] == 500
    assert irr["value_usd"] is None
    assert result["coverage"] == 0.5


def test_price_metadata_is_visible_in_valuation():
    result = summarize_positions(
        [{"asset": "BTC", "quantity": 1, "currency": "USD"}],
        {"BTC": 100},
        {"BTC": {"status": "aggregator_consensus_not_independent",
                 "providers": ["coinlore", "coinpaprika"], "spread_pct": 1.2}},
    )
    row = result["positions"][0]
    assert row["price_quality"] == "aggregator_consensus_not_independent"
    assert row["price_providers"] == ["coinlore", "coinpaprika"]
    assert row["price_spread_pct"] == 1.2


def test_same_asset_in_different_currencies_is_not_combined():
    result = summarize_positions(
        [
            {"asset": "GOLD", "quantity": 1, "currency": "USD"},
            {"asset": "GOLD", "quantity": 2, "currency": "IRR"},
        ],
        {"GOLD": 100},
    )
    assert len(result["positions"]) == 2
    usd = next(row for row in result["positions"] if row["currency"] == "USD")
    irr = next(row for row in result["positions"] if row["currency"] == "IRR")
    assert usd["value_usd"] == 100
    assert irr["value_usd"] is None
