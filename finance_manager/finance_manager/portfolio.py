from collections import defaultdict
import math


def summarize_positions(positions, latest_prices):
    values = defaultdict(float)
    quantities = defaultdict(float)
    priced_assets = set()
    valuation_issues = {}

    for position in positions:
        asset = str(position["asset"]).strip().upper()
        quantity = float(position["quantity"])
        currency = str(position.get("currency") or "USD").strip().upper()
        if not asset or not math.isfinite(quantity) or quantity <= 0:
            raise ValueError("Position asset and quantity must be valid; quantity must be positive")
        quantities[asset] += quantity

        if currency != "USD":
            valuation_issues[asset] = "currency_conversion_unavailable"
            continue

        if asset in latest_prices:
            price = float(latest_prices[asset])
            if not math.isfinite(price) or price <= 0:
                raise ValueError(f"Invalid price for {asset}")
            values[asset] += quantity * price
            priced_assets.add(asset)
        else:
            valuation_issues[asset] = "price_unavailable"

    total = sum(values.values())
    rows = []
    for asset in sorted(quantities):
        value = values.get(asset, 0.0)
        has_price = asset in priced_assets
        rows.append({
            "asset": asset,
            "quantity": quantities[asset],
            "value_usd": value if has_price else None,
            "weight": value / total if has_price and total else None,
            "price_available": has_price,
            "valuation_issue": valuation_issues.get(asset),
        })

    coverage = len(priced_assets) / len(quantities) if quantities else 1.0
    return {
        "total_valued_usd": total,
        "positions": rows,
        "coverage": coverage,
        "valuation_currency": "USD",
        "warning": None if coverage == 1.0 else
            "Incomplete valuation: non-USD holdings without verified FX conversion and assets without a usable USD price are excluded from total.",
    }
