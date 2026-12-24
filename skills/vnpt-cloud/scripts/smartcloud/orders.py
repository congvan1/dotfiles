"""Order validation and submission for SmartCloud resources."""

from __future__ import annotations

from typing import Any

from .client import SmartCloudClient


def validate_order(client: SmartCloudClient, payload: dict) -> Any:
    """Ask SmartCloud to validate an order without submitting it."""
    return client.request("POST", "/orders/validate", body=payload)


def create_order(client: SmartCloudClient, payload: dict) -> Any:
    """Submit an order to SmartCloud."""
    return client.request("POST", "/orders", body=payload)


def create_order_after_validation(client: SmartCloudClient, payload: dict) -> tuple[Any, Any]:
    """Validate an order, then submit it if the response does not report failure."""
    validation = validate_order(client, payload)
    if _validation_failed(validation):
        raise ValueError("SmartCloud rejected order validation; order was not submitted")
    order = create_order(client, payload)
    return validation, order


def _validation_failed(result: Any) -> bool:
    """Recognize common explicit failure fields without guessing on success shape."""
    if isinstance(result, list):
        return any(_validation_failed(item) for item in result)
    if not isinstance(result, dict):
        return False

    for key in ("valid", "isValid", "success", "isSuccess", "canCreate"):
        if result.get(key) is False:
            return True
    status = result.get("status")
    if isinstance(status, str) and status.strip().lower() in {
        "error", "failed", "failure", "invalid", "rejected"
    }:
        return True
    errors = result.get("errors")
    if errors:
        return True
    return any(_validation_failed(value) for value in result.values() if isinstance(value, dict))
