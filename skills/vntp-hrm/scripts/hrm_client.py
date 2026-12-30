"""Shared VNPT HRM session and JSON-RPC client."""

import json
from pathlib import Path
import re
import sys
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASE_URL = "https://hrm.vnpt.vn"
ENV_FILE = Path(__file__).resolve().with_name(".env")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def positive_id(raw):
    value = int(raw)
    if value <= 0:
        raise ValueError("Expected a positive ID")
    return value


def load_session(require_uid=True):
    values = {}
    for raw in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("SESSIONID="):
            values["VNPT_HRM_COOKIE"] = line
            continue
        key, _, value = line.removeprefix("export ").partition("=")
        value = value.strip()
        if len(value) >= 2 and value[0] in ("'", '"') and value[-1] == value[0]:
            value = value[1:-1]
        values[key.strip()] = value

    if "VNPT_HRM_COOKIE" in values:
        for part in values["VNPT_HRM_COOKIE"].split(";"):
            name, _, value = part.strip().partition("=")
            if name == "SESSIONID":
                values["VNPT_HRM_SESSIONID"] = value.removeprefix(r"\u0021")
                if value.startswith(r"\u0021"):
                    values["VNPT_HRM_SESSIONID"] = "!" + values["VNPT_HRM_SESSIONID"]
            elif name == "session_id":
                values["VNPT_HRM_SESSION_ID"] = value

    cookie_pairs = []
    for cookie, key in (("SESSIONID", "VNPT_HRM_SESSIONID"),
                        ("session_id", "VNPT_HRM_SESSION_ID")):
        value = values.get(key, "")
        if not re.fullmatch(r"[\x21\x23-\x2b\x2d-\x3a\x3c-\x5b\x5d-\x7e]+", value):
            raise ValueError(f"Missing or invalid {key} in .env")
        cookie_pairs.append(f"{cookie}={value}")
    cookie = "; ".join([*cookie_pairs, "frontend_lang=vi_VN"])
    if not require_uid or not values.get("VNPT_HRM_UID"):
        return cookie, None
    try:
        uid = positive_id(values.get("VNPT_HRM_UID", ""))
    except ValueError:
        raise ValueError("Missing or invalid VNPT_HRM_UID in .env") from None
    return cookie, uid


def call_rpc(path, params, cookie):
    payload = {
        "jsonrpc": "2.0",
        "method": "call",
        "params": params,
        "id": 1,
    }
    request = Request(
        f"{BASE_URL}{path}",
        data=json.dumps(payload, allow_nan=False).encode("utf-8"),
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Cookie": cookie,
            "Origin": BASE_URL,
            "Referer": f"{BASE_URL}/web",
            "X-Requested-With": "XMLHttpRequest",
        },
    )
    with build_opener(NoRedirect()).open(request, timeout=20) as response:
        result = json.load(response)
    if not isinstance(result, dict) or "error" in result or "result" not in result:
        raise RuntimeError("HRM rejected the request or returned an invalid response.")
    return result["result"]
