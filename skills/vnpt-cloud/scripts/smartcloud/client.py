"""HTTP transport shared by SmartCloud API modules."""

from __future__ import annotations

import json
import subprocess
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .config import SmartCloudConfig


class SmartCloudAPIError(RuntimeError):
    """Raised when the SmartCloud API rejects a request or is unreachable."""


class SmartCloudClient:
    def __init__(self, config: SmartCloudConfig, timeout: float = 30, *, proxy: str | None = None):
        self.config = config
        self.timeout = timeout
        self.proxy = proxy

    def request(
        self,
        method: str,
        path: str,
        *,
        query: str = "",
        body: dict | None = None,
        headers: dict[str, str] | None = None,
    ) -> Any:
        url = f"{self.config.api_base.rstrip('/')}{path}"
        if query:
            url = f"{url}?{query}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        request = Request(
            url,
            data=data,
            headers={
                "Accept": "application/json",
                "Authorization": f"Bearer {self.config.token}",
                "Project-Id": self.config.project_id,
                "RegionId": self.config.region_id,
                **({"Content-Type": "application/json"} if body is not None else {}),
                **(headers or {}),
            },
            method=method,
        )
        if self.proxy:
            return self._request_via_proxy(request)

        try:
            with urlopen(request, timeout=self.timeout) as response:
                payload = response.read().decode("utf-8")
                return json.loads(payload) if payload else None
        except HTTPError as error:
            payload = error.read().decode("utf-8", errors="replace")
            raise SmartCloudAPIError(f"SmartCloud returned HTTP {error.code}: {payload}") from None
        except URLError as error:
            raise SmartCloudAPIError(f"Could not reach SmartCloud API: {error.reason}") from None

    def _request_via_proxy(self, request: Request) -> Any:
        # Pass credentials and the request body through stdin to keep them out of argv.
        options = [
            ("proxy", self.proxy),
            ("noproxy", ""),
            ("url", request.full_url),
            ("request", request.get_method()),
        ]
        options.extend(("header", f"{name}: {value}") for name, value in request.header_items())
        if request.data is not None:
            options.append(("data-binary", request.data.decode("utf-8")))
        curl_config = "".join(f"{name} = {json.dumps(value, ensure_ascii=False)}\n" for name, value in options)

        try:
            result = subprocess.run(
                [
                    "/usr/bin/curl", "--disable", "--silent",
                    "--max-time", str(self.timeout),
                    "--write-out", "\n%{http_code}", "--config", "-",
                ],
                input=curl_config,
                encoding="utf-8",
                capture_output=True,
                check=False,
            )
        except OSError:
            raise SmartCloudAPIError("Could not start curl for the SmartCloud proxy request") from None
        if result.returncode != 0:
            raise SmartCloudAPIError(f"Could not reach SmartCloud API through the proxy (curl exit {result.returncode})")

        payload, _, status = result.stdout.rpartition("\n")
        if int(status) >= 400:
            raise SmartCloudAPIError(f"SmartCloud returned HTTP {status}: {payload}")
        return json.loads(payload) if payload else None
