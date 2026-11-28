"""Inflation and SIP (systematic investment plan) calculators, plus shared input parsing."""
from __future__ import annotations

import math

MAX_YEARS = 100


class InputError(ValueError):
    """Invalid user input. `errors` maps a field name to a human-readable message."""

    def __init__(self, errors):
        super().__init__("Please correct the highlighted fields.")
        self.errors = errors


def parse_number(source, key, label, errors, *, minimum=0.0, maximum=1e12,
                 required=True, default=None):
    """Read a number from a mapping (JSON body or query args). Records problems in `errors`."""
    raw = source.get(key)
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        if required:
            errors[key] = f"{label} is required."
        return default
    try:
        value = float(raw)
    except (TypeError, ValueError):
        errors[key] = f"{label} must be a number."
        return default
    if not math.isfinite(value) or not (minimum <= value <= maximum):
        errors[key] = (f"{label} must be between {minimum:,.4g} and {maximum:,.0f}.")
        return default
    return value


def parse_years(source, errors, required=True, default=None):
    value = parse_number(source, "years", "Time period (years)", errors,
                         minimum=1, maximum=MAX_YEARS, required=required, default=None)
    if value is None:
        return default
    if not value.is_integer():
        errors["years"] = "Time period must be a whole number of years."
        return default
    return int(value)


def inflation_projection(payload, countries):
    """What a sum costs in future and what it is worth in today's money."""
    errors = {}
    amount = parse_number(payload, "amount", "Amount", errors, minimum=1)
    years = parse_years(payload, errors)

    rate = None
    rate_source = ""
    if payload.get("rate") not in (None, ""):
        rate = parse_number(payload, "rate", "Inflation rate", errors, minimum=-5, maximum=100)
        rate_source = "Custom rate"
    else:
        code = payload.get("country")
        if code in countries:
            rate = float(countries[code]["rate"])
            rate_source = f"{countries[code]['name']} default"
        else:
            errors["country"] = "Choose a country or enter an inflation rate."

    if errors:
        raise InputError(errors)

    r = rate / 100
    schedule = []
    for year in range(years + 1):
        factor = (1 + r) ** year
        schedule.append({
            "year": year,
            "cost": round(amount * factor, 2),
            "purchasing_power": round(amount / factor, 2),
            "value_lost_pct": round((1 - 1 / factor) * 100, 2),
        })
    last = schedule[-1]
    return {
        "amount": amount,
        "years": years,
        "rate_used": rate,
        "rate_source": rate_source,
        "future_cost": last["cost"],
        "purchasing_power": last["purchasing_power"],
        "value_lost_pct": last["value_lost_pct"],
        "schedule": schedule,
    }


def sip_projection(payload):
    """Monthly investing with compounding (contribution at the start of each month)."""
    errors = {}
    monthly = parse_number(payload, "monthly", "Monthly investment", errors, minimum=1)
    annual = parse_number(payload, "return_rate", "Expected annual return", errors,
                          minimum=0, maximum=50)
    years = parse_years(payload, errors)
    step_up = parse_number(payload, "step_up", "Annual step-up", errors,
                           minimum=0, maximum=100, required=False, default=0.0)
    if errors:
        raise InputError(errors)

    monthly_rate = annual / 100 / 12
    balance = 0.0
    invested = 0.0
    contribution = monthly
    schedule = []
    for year in range(1, years + 1):
        for _ in range(12):
            balance = (balance + contribution) * (1 + monthly_rate)
            invested += contribution
        schedule.append({
            "year": year,
            "invested": round(invested, 2),
            "value": round(balance, 2),
            "gains": round(balance - invested, 2),
        })
        contribution *= 1 + step_up / 100

    gains = balance - invested
    return {
        "monthly": monthly,
        "return_rate": annual,
        "years": years,
        "step_up": step_up,
        "invested": round(invested, 2),
        "value": round(balance, 2),
        "gains": round(gains, 2),
        "return_pct": round(gains / invested * 100, 2) if invested else 0.0,
        "schedule": schedule,
    }
