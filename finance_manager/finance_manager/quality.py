from datetime import datetime, timezone
import math

def assess_observation(record, now=None, max_age_hours=24):
    now = now or datetime.now(timezone.utc)
    try:
        raw = record["observed_at"]
        if not isinstance(raw, str):
            raise ValueError("timestamp must be text")
        observed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if observed.tzinfo is None:
            observed = observed.replace(tzinfo=timezone.utc)
    except (ValueError, AttributeError, KeyError, TypeError):
        return {"valid": False, "status": "invalid_timestamp", "age_hours": None}
    age = (now - observed.astimezone(timezone.utc)).total_seconds() / 3600
    price = record.get("price_usd")
    if age < -1:
        return {"valid": False, "status": "future_timestamp", "age_hours": age}
    if not isinstance(price, (int, float)) or not math.isfinite(price) or price <= 0:
        return {"valid": False, "status": "invalid_price", "age_hours": age}
    if age > max_age_hours:
        return {"valid": True, "status": "stale", "age_hours": age}
    return {"valid": True, "status": "fresh_single_aggregator", "age_hours": age}

def recommendation_gate(observations, required_independent_sources=2):
    usable = [x for x in observations if x.get("quality") == "verified_independent"]
    if len({x.get("provider") for x in usable}) < required_independent_sources:
        return {"decision": "ABSTAIN", "reason": "Insufficient independently verified sources",
                "recommendation_allowed": False}
    return {"decision": "REVIEW_REQUIRED", "reason": "Data threshold met; portfolio and risk review still required",
            "recommendation_allowed": False}
