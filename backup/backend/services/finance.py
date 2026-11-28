"""Financial calculations and rule-based recommendations for the Dashboard page.

The formulas mirror the client-side logic of the original prototype:
  total expenses = monthly expenses + operating costs
  net profit     = revenue - total expenses
  margin         = net profit / revenue * 100
  break-even     = operating costs * 1.5
"""
from __future__ import annotations

BREAK_EVEN_MULTIPLIER = 1.5   # break-even model from the prototype
OVERHEAD_ALERT_SHARE = 25.0   # show cost-reduction tip when overhead share >= this (%)
LICENSE_SAVINGS_RATE = 0.15   # assumed share of overhead recoverable by consolidating SaaS licences
HIGH_IMPACT_CREDIT = 10_000   # R&D credit at/above this is rated "High" impact
DSO_TARGET_DAYS = 30          # receivables slower than this trigger the cash-flow tip
CURRENT_LABEL = "Current"


def compute_metrics(revenue, expenses, operating):
    total_expenses = expenses + operating
    net_profit = revenue - total_expenses
    profit_margin = round(net_profit / revenue * 100, 1) if revenue > 0 else 0.0
    overhead_share = round(operating / total_expenses * 100, 1) if total_expenses > 0 else 0.0
    break_even = round(operating * BREAK_EVEN_MULTIPLIER)
    revenue_coverage = round(revenue / break_even, 1) if break_even > 0 else None
    return {
        "revenue": revenue,
        "expenses": expenses,
        "operating_costs": operating,
        "total_expenses": total_expenses,
        "net_profit": net_profit,
        "profit_margin": profit_margin,
        "overhead_share": overhead_share,
        "break_even": break_even,
        "revenue_coverage": revenue_coverage,
    }


def build_suggestions(profile, metrics):
    suggestions = []

    rd_spend = profile.get("rd_spend_quarterly", 0) or 0
    if rd_spend > 0:
        rate = profile.get("rd_credit_rate", 0.25)
        cap = profile.get("rd_credit_cap", 12_500)
        credit = min(rd_spend * rate, cap)
        suggestions.append({
            "id": "rd-credits",
            "tag": "Tax Optimization",
            "icon": "lightbulb",
            "title": "Reinvest R&D Credits",
            "body": (f"Your category profile allows for up to ${credit:,.0f} in quarterly "
                     "R&D tax offsets based on recent software engineering expenditures."),
            "impact": "High" if credit >= HIGH_IMPACT_CREDIT else "Medium",
            "action": "Simulate",
        })

    if metrics["overhead_share"] >= OVERHEAD_ALERT_SHARE:
        savings = round(profile["operating_costs"] * LICENSE_SAVINGS_RATE, -2)
        suggestions.append({
            "id": "overhead-audit",
            "tag": "Cost Reduction",
            "icon": "trending_down",
            "title": "Overhead Audit Recommended",
            "body": (f"Operating costs represent {metrics['overhead_share']:.1f}% of your total "
                     "expenditures. Consolidating third-party SaaS licenses could save "
                     f"~${savings:,.0f}/mo."),
            "impact": "Medium",
            "action": "View Audit",
        })

    dso = profile.get("dso_days") or 0
    if dso > DSO_TARGET_DAYS:
        uplift = profile.get("early_payment_uplift_pct", 18)
        suggestions.append({
            "id": "receivables",
            "tag": "Cash Flow Scaling",
            "icon": "rocket_launch",
            "title": "Accelerate Receivables",
            "body": (f"Average DSO (Days Sales Outstanding) is {dso} days. Offering a 2/10 net 30 "
                     f"payment discount could boost liquid reserves by {uplift}%."),
            "impact": "High",
            "action": "Deploy Strategy",
        })

    return suggestions


def _breakeven_note(coverage):
    if coverage is None:
        return "Enter revenue to compare against target"
    if coverage >= 1:
        return f"Currently {coverage:.1f}x above target"
    return f"Currently {coverage:.1f}x of target"


def build_dashboard(profile, history, roadmap, categories):
    revenue = profile["monthly_revenue"]
    expenses = profile["monthly_expenses"]
    operating = profile["operating_costs"]
    metrics = compute_metrics(revenue, expenses, operating)
    avg_margin = profile.get("industry_avg_margin", 35)

    previous = history[-1] if history else None
    revenue_change = None
    if previous and previous["revenue"] > 0:
        revenue_change = round((revenue - previous["revenue"]) / previous["revenue"] * 100, 1)

    chart = [
        {"label": h["label"], "revenue": h["revenue"], "expenses": h["expenses"], "current": False}
        for h in history
    ]
    chart.append({"label": CURRENT_LABEL, "revenue": revenue,
                  "expenses": metrics["total_expenses"], "current": True})

    steps = sorted(roadmap, key=lambda s: s["phase"])
    completed = sum(1 for s in steps if s["status"] == "completed")

    net = metrics["net_profit"]
    cards = {
        "revenue_note": (f"{revenue_change:+.1f}% vs last month"
                         if revenue_change is not None else "No prior month on record"),
        "expenses_note": "Includes operating costs",
        "profit_note": "Healthy cash flow" if net > 0 else ("Break-even" if net == 0 else "Negative cash flow"),
        "margin_note": f"{'Above' if metrics['profit_margin'] >= avg_margin else 'Below'} industry avg ({avg_margin:g}%)",
        "breakeven_note": _breakeven_note(metrics["revenue_coverage"]),
    }

    return {
        "profile": {k: profile.get(k) for k in (
            "id", "name", "category", "status", "monthly_revenue",
            "monthly_expenses", "operating_costs", "updated_at")},
        "categories": categories,
        "metrics": metrics,
        "revenue_change": revenue_change,
        "cards": cards,
        "history": chart,
        "suggestions": build_suggestions(profile, metrics),
        "roadmap": {
            "progress_label": f"Progress: {completed} of {len(steps)} Completed",
            "completed": completed,
            "total": len(steps),
            "steps": steps,
        },
    }
