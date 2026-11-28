"""Investment holdings: validation and portfolio summary (values in INR)."""
from __future__ import annotations

from backend.services.calculators import parse_number, InputError

ASSET_TYPES = ["Equity", "Mutual Fund", "Bond", "Gold", "Cash & Deposits", "Real Estate", "Other"]
MAX_NAME = 60


def validate_holding(payload):
    errors = {}
    name = str(payload.get("name") or "").strip()
    if not name:
        errors["name"] = "Name is required."
    elif len(name) > MAX_NAME:
        errors["name"] = f"Name must be {MAX_NAME} characters or fewer."
    symbol = str(payload.get("symbol") or "").strip().upper()[:15]
    asset_type = payload.get("asset_type")
    if asset_type not in ASSET_TYPES:
        errors["asset_type"] = "Choose a valid asset type."
    units = parse_number(payload, "units", "Units", errors, minimum=0.0001)
    avg_cost = parse_number(payload, "avg_cost", "Average cost", errors, minimum=0)
    current_price = parse_number(payload, "current_price", "Current price", errors, minimum=0)
    if errors:
        return None, errors
    return {
        "name": name, "symbol": symbol, "asset_type": asset_type,
        "units": units, "avg_cost": round(avg_cost, 2),
        "current_price": round(current_price, 2),
    }, {}


def summarise(holdings):
    rows = []
    invested_total = 0.0
    value_total = 0.0
    by_type = {}
    for h in holdings:
        invested = h["units"] * h["avg_cost"]
        value = h["units"] * h["current_price"]
        gain = value - invested
        invested_total += invested
        value_total += value
        by_type[h["asset_type"]] = by_type.get(h["asset_type"], 0.0) + value
        rows.append({
            **h,
            "invested": round(invested, 2),
            "value": round(value, 2),
            "gain": round(gain, 2),
            "gain_pct": round(gain / invested * 100, 2) if invested else 0.0,
        })
    gain_total = value_total - invested_total
    allocation = [
        {"type": t, "value": round(v, 2),
         "share_pct": round(v / value_total * 100, 2) if value_total else 0.0}
        for t, v in sorted(by_type.items(), key=lambda kv: kv[1], reverse=True)
    ]
    return {
        "holdings": rows,
        "totals": {
            "invested": round(invested_total, 2),
            "value": round(value_total, 2),
            "gain": round(gain_total, 2),
            "gain_pct": round(gain_total / invested_total * 100, 2) if invested_total else 0.0,
        },
        "allocation": allocation,
        "asset_types": ASSET_TYPES,
    }
