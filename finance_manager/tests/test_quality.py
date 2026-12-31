from datetime import datetime, timezone, timedelta
from finance_manager.quality import assess_observation, recommendation_gate

def test_freshness_and_single_aggregator_label():
    now = datetime.now(timezone.utc)
    item = {"observed_at": now.isoformat(), "price_usd": 123.0}
    assert assess_observation(item, now)["status"] == "fresh_single_aggregator"

def test_stale_data_flagged():
    old = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    assert assess_observation({"observed_at": old, "price_usd": 2}, max_age_hours=24)["status"] == "stale"

def test_one_aggregator_cannot_unlock_recommendation():
    result = recommendation_gate([{"provider":"coinpaprika","quality":"aggregator_unverified"}])
    assert result["decision"] == "ABSTAIN"
    assert result["recommendation_allowed"] is False
