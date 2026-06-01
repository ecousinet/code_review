from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

from .models import ScoringResult


def compute_score(transactions):
    """Compute score inputs exclusively from imported transaction rows."""
    monthly_totals = defaultdict(lambda: {"income": Decimal("0"), "outflow": Decimal("0")})
    for transaction in transactions:
        month = transaction.date.strftime("%Y-%m")
        if transaction.amount > 0:
            monthly_totals[month]["income"] += transaction.amount
        elif transaction.amount < 0:
            monthly_totals[month]["outflow"] += abs(transaction.amount)

    month_count = max(len(monthly_totals), 1)
    monthly_income = sum((row["income"] for row in monthly_totals.values()), Decimal("0")) / month_count
    monthly_outflow = sum((row["outflow"] for row in monthly_totals.values()), Decimal("0")) / month_count
    monthly_income = monthly_income.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    monthly_outflow = monthly_outflow.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    ratio = monthly_income / max(monthly_outflow, Decimal("1"))

    if ratio >= Decimal("1.5") and monthly_income >= Decimal("2000"):
        band = ScoringResult.Band.HIGH
    elif ratio < Decimal("1.05") or monthly_income < Decimal("800"):
        band = ScoringResult.Band.LOW
    else:
        band = ScoringResult.Band.MEDIUM

    score = int(min(Decimal("100"), max(Decimal("0"), ratio * Decimal("50"))).quantize(Decimal("1")))
    return {
        "monthly_income": monthly_income,
        "monthly_outflow": monthly_outflow,
        "score": score,
        "score_band": band,
    }

