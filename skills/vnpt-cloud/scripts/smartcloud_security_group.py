"""Small client for creating VNPT SmartCloud security-group rules."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


RULE_PATH = "/provisions/security_group/rule"


class SmartCloudAPIError(RuntimeError):
    """Raised when SmartCloud rejects a rule request or cannot be reached."""


def create_security_group_rule(
    rule: dict[str, Any],
    *,
    token: str | None = None,
    project_id: str | None = None,
    region_id: str | None = None,
    api_base: str | None = None,
    timeout: float = 30,
) -> dict[str, Any]:
    """Create one rule using a JSON-compatible rule payload.

    If omitted, connection settings are read from SMARTCLOUD_TOKEN,
    SMARTCLOUD_PROJECT_ID, SMARTCLOUD_REGION_ID, and SMARTCLOUD_API_BASE.
    """
    token = token or os.environ.get("SMARTCLOUD_TOKEN")
    project_id = project_id or os.environ.get("SMARTCLOUD_PROJECT_ID")
    region_id = region_id or os.environ.get("SMARTCLOUD_REGION_ID")
    api_base = api_base or os.environ.get("SMARTCLOUD_API_BASE")
    if not token:
        raise ValueError("Set SMARTCLOUD_TOKEN or pass token explicitly")
    if not project_id or not region_id:
        raise ValueError("Set project_id and region_id or their environment variables")
    if not api_base:
        raise ValueError("Set SMARTCLOUD_API_BASE or pass api_base explicitly")
    if not isinstance(rule, dict):
        raise TypeError("rule must be a JSON object")

    payload = {**rule, "projectId": rule.get("projectId", project_id), "region": rule.get("region", region_id)}
    request = Request(
        f"{api_base.rstrip('/')}{RULE_PATH}",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Accept": "application/json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Project-Id": str(project_id),
            "RegionId": str(region_id),
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8")
            return {"status": response.status, "body": _decode_body(body)}
    except HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        raise SmartCloudAPIError(
            f"SmartCloud returned HTTP {error.code}: {body}"
        ) from None
    except URLError as error:
        raise SmartCloudAPIError(f"Could not reach SmartCloud API: {error.reason}") from None


def create_rule_from_file(path: str | Path, **client_options: Any) -> dict[str, Any]:
    """Load a rule object from JSON and submit it."""
    with Path(path).open(encoding="utf-8") as file:
        rule = json.load(file)
    if not isinstance(rule, dict):
        raise ValueError("JSON input must contain one rule object")
    return create_security_group_rule(rule, **client_options)


def delete_security_group_rule(
    rule_id: str,
    *,
    token: str | None = None,
    project_id: str | None = None,
    region_id: str | None = None,
    api_base: str | None = None,
    timeout: float = 30,
) -> dict[str, Any]:
    """Delete one rule by ID using the captured SmartCloud request format."""
    token = token or os.environ.get("SMARTCLOUD_TOKEN")
    project_id = project_id or os.environ.get("SMARTCLOUD_PROJECT_ID")
    region_id = region_id or os.environ.get("SMARTCLOUD_REGION_ID")
    api_base = api_base or os.environ.get("SMARTCLOUD_API_BASE")
    user_id = os.environ.get("SMARTCLOUD_USER_ID")
    if not token:
        raise ValueError("Set SMARTCLOUD_TOKEN or pass token explicitly")
    if not project_id or not region_id or not user_id:
        raise ValueError(
            "Set SMARTCLOUD_PROJECT_ID, SMARTCLOUD_REGION_ID, and SMARTCLOUD_USER_ID"
        )
    if not rule_id:
        raise ValueError("rule_id is required")
    if not api_base:
        raise ValueError("Set SMARTCLOUD_API_BASE or pass api_base explicitly")

    payload = {
        "id": rule_id,
        "userId": int(user_id),
        "regionId": int(region_id),
        "projectId": int(project_id),
    }
    request = Request(
        f"{api_base.rstrip('/')}{RULE_PATH}",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Accept": "application/json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Project-Id": str(project_id),
            "RegionId": str(region_id),
        },
        method="DELETE",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8")
            return {"status": response.status, "body": _decode_body(body)}
    except HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        raise SmartCloudAPIError(
            f"SmartCloud returned HTTP {error.code}: {body}"
        ) from None
    except URLError as error:
        raise SmartCloudAPIError(f"Could not reach SmartCloud API: {error.reason}") from None


def _decode_body(body: str) -> Any:
    if not body:
        return None
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        return body


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Create a SmartCloud security-group rule")
    subparsers = parser.add_subparsers(dest="command", required=True)
    create_parser = subparsers.add_parser("create", help="Create a rule from JSON")
    create_parser.add_argument("rule_json", help="Path to a JSON rule payload")
    delete_parser = subparsers.add_parser("delete", help="Delete a rule by ID")
    delete_parser.add_argument("rule_id", help="Rule ID returned by SmartCloud")
    args = parser.parse_args()
    if args.command == "create":
        result = create_rule_from_file(args.rule_json)
    else:
        result = delete_security_group_rule(args.rule_id)
    print(json.dumps(result, ensure_ascii=False, indent=2))
