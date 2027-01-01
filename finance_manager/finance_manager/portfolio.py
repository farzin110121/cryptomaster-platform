from collections import defaultdict
import math


def summarize_positions(positions, latest_prices, price_metadata=None):
    price_metadata = price_metadata or {}
    quantities = defaultdict(float)
    values = defaultdict(float)
    priced = set()
    issues = {}

    for position in positions:
        asset = str(position["asset"]).strip().upper()
        quantity = float(position["quantity"])
        currency = str(position.get("currency") or "USD").strip().upper()
        key = (asset, currency)
        if not asset or not math.isfinite(quantity) or quantity <= 0:
            raise ValueError("Position asset and quantity must be valid; quantity must be positive")
        quantities[key] += quantity

        if currency != "USD":
            issues[key] = "currency_conversion_unavailable"
            continue

        if asset in latest_prices:
            price = float(latest_prices[asset])
            if not math.isfinite(price) or price <= 0:
                raise ValueError(f"Invalid price for {asset}")
            values[key] += quantity * price
            priced.add(key)
        else:
            issues[key] = price_metadata.get(asset, {}).get("status", "price_unavailable")

    total = sum(values.values())
    rows = []
    for key in sorted(quantities, key=lambda item: (item[0], item[1] != "USD", item[1])):
        asset, currency = key
        value = values.get(key, 0.0)
        has_price = key in priced
        rows.append({
            "asset": asset,
            "currency": currency,
            "quantity": quantities[key],
            "value_usd": value if has_price else None,
            "weight": value / total if has_price and total else None,
            "price_available": has_price,
            "valuation_issue": issues.get(key),
            "price_quality": price_metadata.get(asset, {}).get("status", "unknown"),
            "price_providers": price_metadata.get(asset, {}).get("providers", []),
            "price_spread_pct": price_metadata.get(asset, {}).get("spread_pct"),
        })

    coverage = len(priced) / len(quantities) if quantities else 1.0
    return {
        "total_valued_usd": total,
        "positions": rows,
        "coverage": coverage,
        "valuation_currency": "USD",
        "warning": None if coverage == 1.0 else
            "Incomplete valuation: non-USD holdings without verified FX conversion, conflicting provider prices, and assets without a fresh usable USD price are excluded from total.",
    }
