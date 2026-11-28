"""Input validation for the financial parameters form."""
import math

MAX_AMOUNT = 1_000_000_000
MAX_NAME_LENGTH = 80

NUMERIC_FIELDS = (
    ("revenue", "monthly_revenue", "Monthly revenue"),
    ("expenses", "monthly_expenses", "Monthly expenses"),
    ("operating", "operating_costs", "Operating costs"),
)


def validate_financials(payload, categories):
    """Return (clean_updates, errors). errors maps form field -> message."""
    errors = {}
    updates = {}

    name = str(payload.get("name") or "").strip()
    if not name:
        errors["name"] = "Business name is required."
    elif len(name) > MAX_NAME_LENGTH:
        errors["name"] = f"Business name must be {MAX_NAME_LENGTH} characters or fewer."
    else:
        updates["name"] = name

    category = payload.get("category")
    if category in categories:
        updates["category"] = category
    else:
        errors["category"] = "Choose a valid business category."

    for key, field, label in NUMERIC_FIELDS:
        raw = payload.get(key)
        if raw is None or (isinstance(raw, str) and not raw.strip()):
            errors[key] = f"{label} is required."
            continue
        try:
            value = float(raw)
        except (TypeError, ValueError):
            errors[key] = f"{label} must be a number."
            continue
        if not math.isfinite(value) or value < 0:
            errors[key] = f"{label} cannot be negative."
        elif value > MAX_AMOUNT:
            errors[key] = f"{label} exceeds the allowed maximum."
        else:
            updates[field] = int(value) if value.is_integer() else round(value, 2)

    return updates, errors
