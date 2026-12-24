#!/usr/bin/env python3
"""Call the VNPT Jira Data Center REST API without an MCP server."""

import argparse
import json
import os
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

JIRA_URL = "https://one-ai.vnpt.vn"
ENV_FILE = Path(__file__).resolve().parents[1] / ".env"
TOKEN_NAME = "JIRA_PERSONAL_TOKEN"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def load_token():
    token = os.environ.get(TOKEN_NAME, "").strip()
    if not token and ENV_FILE.is_file():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip() == TOKEN_NAME:
                token = value.strip()
                if len(token) >= 2 and token[0] == token[-1] and token[0] in "\"'":
                    token = token[1:-1]
    if not token or token == "paste-your-pat-here" or any(c.isspace() for c in token):
        raise ValueError(f"Set {TOKEN_NAME} in {ENV_FILE} or in the environment.")
    return token


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", choices=("GET", "POST", "PUT"))
    parser.add_argument("endpoint", help="Jira REST path, optionally with a query string")
    args = parser.parse_args()
    endpoint = urlsplit(args.endpoint)
    if endpoint.scheme or endpoint.netloc or endpoint.fragment or not endpoint.path.startswith("/rest/api/2/"):
        parser.error("Use a relative Jira Data Center endpoint starting with /rest/api/2/.")

    try:
        token = load_token()
        headers = {"Accept": "application/json", "Authorization": f"Bearer {token}"}
        body = None
        if args.method != "GET":
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise ValueError("Pass a JSON object on stdin for POST or PUT.")
            body = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        request = Request(JIRA_URL + args.endpoint, data=body, headers=headers, method=args.method)
        with build_opener(NoRedirect()).open(request, timeout=30) as response:
            output = response.read().decode("utf-8").replace(token, "[redacted]")
            if output:
                print(output)
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        try:
            messages = json.loads(detail)
            detail = json.dumps({k: messages[k] for k in ("errorMessages", "errors") if k in messages}, ensure_ascii=False) if isinstance(messages, dict) else ""
        except ValueError:
            detail = ""
        print(f"Jira HTTP {error.code}: {detail}".replace(token, "[redacted]"), file=sys.stderr)
        return 1
    except (URLError, TimeoutError, OSError, ValueError) as error:
        print(f"Jira request failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
