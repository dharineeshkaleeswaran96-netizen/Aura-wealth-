"""Currency rates. Tries a free live feed (Frankfurter / European Central Bank),
falls back to bundled sample rates when offline."""
from __future__ import annotations

import json
import time
import urllib.request

from backend.services.calculators import InputError

LIVE_URL = "https://api.frankfurter.app/latest?from=USD"
CACHE_SECONDS = 3600
_cache = {"fetched_at": 0.0, "payload": None}


def _fetch_live(timeout=4):
    now = time.time()
    if _cache["payload"] and now - _cache["fetched_at"] < CACHE_SECONDS:
        return _cache["payload"]
    try:
        with urllib.request.urlopen(LIVE_URL, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        payload = {"rates": {k: float(v) for k, v in data["rates"].items()}, "date": data["date"]}
    except Exception:  # offline, DNS failure, timeout, malformed response
        return None
    _cache.update(fetched_at=now, payload=payload)
    return payload


def get_rates(store, live=True):
    """Return all rates quoted per 1 USD, with a source label."""
    sample = store.read("fx_rates.json")
    fetched = _fetch_live() if live else None

    rates, sources = {}, set()
    for code, sample_rate in sample["rates"].items():
        if code == "USD":
            rates[code] = 1.0
        elif fetched and code in fetched["rates"]:
            rates[code] = fetched["rates"][code]
            sources.add("live")
        else:
            rates[code] = sample_rate
            sources.add("sample")

    if sources == {"live"}:
        source = "live"
    elif "live" in sources:
        source = "mixed"
    else:
        source = "sample"
    as_of = (f"{fetched['date']} (European Central Bank via Frankfurter)"
             if fetched and source != "sample" else sample["as_of"])
    return {"base": "USD", "rates": rates, "currencies": sample["currencies"],
            "source": source, "as_of": as_of}


def _check_codes(data, errors, **codes):
    for field, code in codes.items():
        if code not in data["rates"]:
            errors[field] = "Unknown currency code."


def rates_against(data, base):
    errors = {}
    _check_codes(data, errors, base=base)
    if errors:
        raise InputError(errors)
    base_rate = data["rates"][base]
    return {
        "base": base,
        "rates": {c: r / base_rate for c, r in data["rates"].items() if c != base},
        "source": data["source"],
        "as_of": data["as_of"],
    }


def convert(amount, src, dst, data):
    errors = {}
    _check_codes(data, errors, **{"from": src, "to": dst})
    if errors:
        raise InputError(errors)
    rate = data["rates"][dst] / data["rates"][src]
    return {
        "amount": amount, "from": src, "to": dst,
        "rate": round(rate, 6),
        "converted": round(amount * rate, 2),
        "source": data["source"], "as_of": data["as_of"],
    }
