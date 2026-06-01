from datetime import date
from decimal import Decimal

from dateutil.relativedelta import relativedelta
from django.conf import settings


def fetch_transactions(provider, credentials):
    """Return canned transactions without making a network request."""
    if not provider.strip():
        raise ValueError("Provider is required.")
    if not isinstance(credentials, dict) or not credentials:
        raise ValueError("Dummy credentials are required.")
    if not settings.MOCK_OPEN_BANKING_BASE_URL.startswith("mock://"):
        raise ValueError("Only the local mock banking provider is supported.")

    today = date.today()
    transactions = []
    templates = [
        ("Salary", Decimal("3200.00"), "income"),
        ("Rent", Decimal("-1100.00"), "housing"),
        ("Groceries", Decimal("-360.00"), "groceries"),
        ("Utilities", Decimal("-145.00"), "utilities"),
        ("Transport", Decimal("-120.00"), "transport"),
    ]
    for months_ago in range(3):
        month_date = today - relativedelta(months=months_ago)
        for day, (description, amount, category) in enumerate(templates, start=1):
            transactions.append(
                {
                    "date": month_date.replace(day=min(day * 4, 28)),
                    "amount": amount,
                    "description": description,
                    "category": category,
                }
            )
    return transactions

