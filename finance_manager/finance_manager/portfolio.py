from collections import defaultdict
import math


def summarize_positions(positions, latest_prices):
    # Keep currencies separate: never apply a USD quote to another currency's quantity.
    quantities = defaultdict(float)
    values = defaultdict(float)
    priced_keys = set()
    valuation_issues = {}

    for position in positions:
        asset = str(position["asset"]).strip().upper()
        quantity = float(position["quantity"])
        currency = str(position.get("currency") or "USD").strip().upper()
        key = (asset, currency)
        if not asset or not math.isfinite(quantity) or quantity <= 0:
            raise ValueError("Position asset and quantity must be valid; quantity must be positive")
        quantities[key] += quantity

        if currency != "USD":
            valuation_issues[key] = "currency_conversion_unavailable"
            continue

        if asset in latest_prices:
            price = float(latest_prices[asset])
            if not math.isfinite(price) or price <= 0:
                raise ValueError(f"Invalid price for {asset}")
            values[key] += quantity * price
            priced_keys.add(key)
        else:
            valuation_issues[key] = "price_unavailable"

    total = sum(values.values())
    rows = []
    for key in sorted(quantities):
        asset, currency = key
        value = values.get(key, 0.0)
        has_price = key in priced_keys
        rows.append({
            "asset": asset,
            "currency": currency,
            "quantity": quantities[key],
            "value_usd": value if has_price else None,
            "weight": value / total if has_price and total else None,
            "price_available": has_price,
            "valuation_issue": valuation_issues.get(key),
        })

    coverage = len(priced_keys) / len(quantities) if quantities else 1.0
    return {
        "total_valued_usd": total,
        "positions": rows,
        "coverage": coverage,
        "valuation_currency": "USD",
        "warning": None if coverage == 1.0 else
            "Incomplete valuation: non-USD holdings without verified FX conversion and assets without a usable USD price are excluded from total.",
    }
