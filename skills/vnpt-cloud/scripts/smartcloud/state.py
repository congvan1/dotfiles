"""Local state tracking for resources created through the SmartCloud API."""

from __future__ import annotations

import fcntl
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

STATE_DIR = Path(os.environ.get("SMARTCLOUD_STATE_DIR", Path.cwd() / "state"))
STATE_FILE = STATE_DIR / "resources.json"
LOCK_FILE = STATE_DIR / ".lock"
_SENSITIVE_KEYS = ("password", "token", "authorization", "secret", "privatekey", "private_key")


def load_state() -> dict:
    """Load local resource state, returning an empty state when not initialized."""
    if not STATE_FILE.exists():
        return {"schema_version": 1, "resources": []}
    with STATE_FILE.open(encoding="utf-8") as file:
        state = json.load(file)
    if state.get("schema_version") != 1 or not isinstance(state.get("resources"), list):
        raise ValueError(f"Unsupported or malformed SmartCloud state file: {STATE_FILE}")
    return state


def record_created_resource(
    client,
    resource_type: str,
    response: Any,
    *,
    request_payload: dict | None = None,
) -> dict:
    """Persist a sanitized API response after a successful create operation."""
    config = client.config
    safe_response = _sanitize(response)
    safe_request = _sanitize(request_payload) if request_payload is not None else None
    name = _resource_name(safe_response) or _request_name(safe_request)
    record = {
        "resource_type": resource_type,
        "resource_id": _resource_id(safe_response),
        "name": name,
        "project_id": str(config.project_id),
        "region_id": str(config.region_id),
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "request": safe_request,
        "response": safe_response,
    }
    _write_record(record)
    return record


def mark_resource_deleted(resource_type: str, name: str) -> None:
    """Mark a tracked resource deleted after the provider confirms deletion."""
    with _locked_state() as state:
        for record in state["resources"]:
            if record.get("resource_type") == resource_type and record.get("name") == name:
                record["deleted_at"] = datetime.now(timezone.utc).isoformat()
                record["state"] = "deleted"
        _write_state(state)


def _write_record(record: dict) -> None:
    with _locked_state() as state:
        key = (record["resource_type"], record["resource_id"], record["name"])
        for index, existing in enumerate(state["resources"]):
            existing_key = (
                existing.get("resource_type"),
                existing.get("resource_id"),
                existing.get("name"),
            )
            if key == existing_key and (record["resource_id"] or record["name"]):
                state["resources"][index] = record
                break
        else:
            state["resources"].append(record)
        _write_state(state)


class _locked_state:
    def __enter__(self):
        STATE_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
        os.chmod(STATE_DIR, 0o700)
        self.lock = LOCK_FILE.open("a+")
        os.chmod(LOCK_FILE, 0o600)
        fcntl.flock(self.lock.fileno(), fcntl.LOCK_EX)
        self.state = load_state()
        return self.state

    def __exit__(self, exc_type, exc, traceback):
        fcntl.flock(self.lock.fileno(), fcntl.LOCK_UN)
        self.lock.close()


def _write_state(state: dict) -> None:
    STATE_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(STATE_DIR, 0o700)
    handle, temporary_path = tempfile.mkstemp(prefix=".resources-", suffix=".tmp", dir=STATE_DIR)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            json.dump(state, file, ensure_ascii=False, indent=2)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.chmod(temporary_path, 0o600)
        os.replace(temporary_path, STATE_FILE)
    finally:
        if os.path.exists(temporary_path):
            os.unlink(temporary_path)


def _sanitize(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: "[REDACTED]" if any(marker in key.lower() for marker in _SENSITIVE_KEYS) else _sanitize(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_sanitize(item) for item in value]
    if isinstance(value, str):
        try:
            decoded = json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return value
        if isinstance(decoded, (dict, list)):
            return json.dumps(_sanitize(decoded), ensure_ascii=False)
    return value


def _resource_id(response: Any) -> str | None:
    if isinstance(response, dict):
        for key in ("id", "orderId", "order_id", "cloudId", "cloud_id"):
            if response.get(key) is not None:
                return str(response[key])
        for key in ("data", "result", "resource", "order"):
            found = _resource_id(response.get(key))
            if found:
                return found
    return None


def _resource_name(response: Any) -> str | list[str] | None:
    if isinstance(response, dict):
        if response.get("name"):
            return str(response["name"])
        for key in ("data", "result", "resource", "order"):
            found = _resource_name(response.get(key))
            if found:
                return found
    return None


def _request_name(payload: Any) -> str | list[str] | None:
    if not isinstance(payload, dict):
        return None
    if payload.get("name"):
        return str(payload["name"])
    names = []
    for item in payload.get("orderItems", []):
        specification = item.get("specification")
        if isinstance(specification, str):
            try:
                specification = json.loads(specification)
            except json.JSONDecodeError:
                continue
        if isinstance(specification, dict) and specification.get("serviceName"):
            names.append(str(specification["serviceName"]))
    return names or None
