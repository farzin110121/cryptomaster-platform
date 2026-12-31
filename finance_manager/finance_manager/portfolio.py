from collections import defaultdict

def summarize_positions(positions, latest_prices):
    values = defaultdict(float)
    quantities = defaultdict(float)
    for p in positions:
        asset = p["asset"].upper()
        qty = float(p["quantity"])
        if qty < 0:
            raise ValueError("Negative positions are not supported in this portfolio ledger")
        quantities[asset] += qty
        if asset in latest_prices:
            values[asset] += qty * float(latest_prices[asset])
    total = sum(values.values())
    rows = []
    for asset in sorted(quantities):
        value = values.get(asset, 0.0)
        rows.append({"asset": asset, "quantity": quantities[asset], "value_usd": value,
                     "weight": value / total if total else None,
                     "price_available": asset in latest_prices})
    return {"total_valued_usd": total, "positions": rows,
            "coverage": sum(1 for r in rows if r["price_available"]) / len(rows) if rows else 1.0}
