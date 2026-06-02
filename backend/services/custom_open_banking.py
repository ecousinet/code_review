from datetime import date
from decimal import Decimal, InvalidOperation
from urllib.parse import urljoin

import requests


REQUEST_TIMEOUT_SECONDS = 5
MAX_REQUEST_ATTEMPTS = 2
MAX_IMPORTED_TRANSACTIONS = 500
MAX_ERROR_BODY_LENGTH = 4096


class ProviderError(Exception):
    """Raised when a custom provider cannot return usable transactions."""


def _provider_response_error(message, response):
    body = response.text[:MAX_ERROR_BODY_LENGTH]
    return ProviderError(f"{message} Upstream response: {body}")


def fetch_custom_transactions(provider_base_url):
    """Fetch and normalize transactions from a custom open-banking provider."""
    transactions_url = urljoin(f"{provider_base_url.rstrip('/')}/", "transactions")
    for attempt in range(MAX_REQUEST_ATTEMPTS):
        try:
            response = requests.get(transactions_url, timeout=REQUEST_TIMEOUT_SECONDS)
            response.raise_for_status()
            break
        except requests.RequestException as exc:
            if attempt == MAX_REQUEST_ATTEMPTS - 1:
                if exc.response is not None:
                    raise _provider_response_error("The custom provider returned an error.", exc.response) from exc
                raise ProviderError("The custom provider could not be reached.") from exc

    try:
        payload = response.json()
    except ValueError as exc:
        raise _provider_response_error("The custom provider returned invalid JSON.", response) from exc

    if not isinstance(payload, dict) or not isinstance(payload.get("transactions"), list):
        raise _provider_response_error("The custom provider response is missing transactions.", response)
    if len(payload["transactions"]) > MAX_IMPORTED_TRANSACTIONS:
        raise ProviderError("The custom provider returned too many transactions.")

    return [_normalize_transaction(row) for row in payload["transactions"]]


def _normalize_transaction(row):
    if not isinstance(row, dict):
        raise ProviderError("The custom provider returned an invalid transaction.")
    try:
        transaction_date = date.fromisoformat(row["date"])
        amount = Decimal(str(row["amount"])).quantize(Decimal("0.01"))
        description = str(row["description"]).strip()
        category = str(row["category"]).strip()
    except (InvalidOperation, KeyError, TypeError, ValueError) as exc:
        raise ProviderError("The custom provider returned an invalid transaction.") from exc

    if not description or not category:
        raise ProviderError("The custom provider returned an invalid transaction.")
    if len(description) > 255 or len(category) > 100:
        raise ProviderError("The custom provider returned an invalid transaction.")
    return {
        "date": transaction_date,
        "amount": amount,
        "description": description,
        "category": category,
    }
