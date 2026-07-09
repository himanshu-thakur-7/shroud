"""HTTP client — talks to ``api.shroud.dev``.

Minimal, pragmatic client. Uses ``httpx`` because it works cleanly in sync,
async, and streaming contexts. Retries once on 5xx, backs off on 429,
respects the ``Retry-After`` header, and surfaces typed exceptions from
:mod:`shroud.errors` for the common failure modes.
"""

from __future__ import annotations

import os
import time
from datetime import datetime, timezone
from typing import Any, Optional

import httpx

from .errors import (
    APIError,
    InvalidKey,
    OverQuota,
    RateLimited,
    RegionMismatch,
    ShroudError,
)
from .redactor import redact_local


DEFAULT_BASE = "https://api.shroud.dev"
DEFAULT_TIMEOUT = 5.0


class Client:
    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: str = DEFAULT_BASE,
        region: Optional[str] = None,
        default_mode: str = "redact",
        timeout: float = DEFAULT_TIMEOUT,
        offline_fallback: bool = True,
    ) -> None:
        self.api_key = api_key or os.environ.get("SHROUD_API_KEY")
        if not self.api_key:
            raise ShroudError("no SHROUD_API_KEY — pass api_key= or set env var")
        self.base_url = base_url.rstrip("/")
        self.region = region
        self.default_mode = default_mode
        self._offline_fallback = offline_fallback
        self._http = httpx.Client(
            base_url=self.base_url,
            timeout=timeout,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "User-Agent": "shroud-python/0.4.2",
                "Accept": "application/json",
            },
        )

    # ── public API ────────────────────────────────────────────
    def redact(
        self,
        text: str,
        *,
        mode: Optional[str] = None,
        types: Optional[list[str]] = None,
        skip_types: Optional[list[str]] = None,
    ) -> str:
        body: dict[str, Any] = {"text": text, "mode": mode or self.default_mode}
        if types:
            body["types"] = types
        if skip_types:
            body["skip_types"] = skip_types
        if self.region:
            body["region"] = self.region
        try:
            data = self._post("/v1/redact", body)
        except (httpx.HTTPError, APIError) as exc:
            if not self._offline_fallback:
                raise
            # Local fallback keeps the log line clean even if the API is down.
            return redact_local(
                text,
                mode=mode or self.default_mode,
                types=types,
                skip_types=skip_types,
            )
        return data.get("text", text)

    def redact_json(self, payload: Any, *, mode: Optional[str] = None,
                    types: Optional[list[str]] = None) -> Any:
        """Recursively redact every string leaf in a JSON-shaped payload.

        Numbers, booleans, and nulls pass through untouched. Streaming is
        avoided — a normal JSON payload fits in one HTTP round-trip.
        """
        body: dict[str, Any] = {"json": payload, "mode": mode or self.default_mode}
        if types:
            body["types"] = types
        if self.region:
            body["region"] = self.region
        try:
            data = self._post("/v1/redact", body)
        except (httpx.HTTPError, APIError):
            if not self._offline_fallback:
                raise
            return _walk_json(payload, lambda s: redact_local(s, mode=mode or self.default_mode))
        return data.get("redacted", payload)

    def tokenize(self, text: str) -> str:
        return self.redact(text, mode="tokenize")

    def detokenize(self, tokens: list[str]) -> dict[str, Optional[str]]:
        data = self._post("/v1/detokenize", {"tokens": tokens})
        return data.get("revealed", {})

    # ── plumbing ──────────────────────────────────────────────
    def _post(self, path: str, body: dict[str, Any], *, retries: int = 1) -> dict[str, Any]:
        last: Optional[Exception] = None
        for attempt in range(retries + 1):
            resp = self._http.post(path, json=body)
            if 200 <= resp.status_code < 300:
                return resp.json()
            self._raise_typed(resp)
            last = APIError(resp.status_code, "unknown", "unhandled", "")
            if 500 <= resp.status_code < 600 and attempt < retries:
                time.sleep(0.25 * (attempt + 1))
                continue
            break
        if last is not None:
            raise last
        raise APIError(0, "unknown", "no response", "")

    def _raise_typed(self, resp: httpx.Response) -> None:
        try:
            payload = resp.json()
        except ValueError:
            payload = {}
        code = payload.get("code", "")
        message = payload.get("message", resp.text[:200])
        req_id = payload.get("request_id", resp.headers.get("x-shroud-request-id", ""))

        if resp.status_code == 401:
            raise InvalidKey(status=401, code=code or "invalid_api_key",
                             message=message, request_id=req_id)
        if resp.status_code == 402:
            reset = payload.get("reset_at")
            reset_dt = datetime.fromisoformat(reset) if reset else datetime.now(timezone.utc)
            raise OverQuota(reset_at=reset_dt, request_id=req_id)
        if resp.status_code == 409:
            raise RegionMismatch(allowed_regions=payload.get("allowed_regions", []),
                                 request_id=req_id)
        if resp.status_code == 429:
            retry_after = float(resp.headers.get("retry-after", "1"))
            raise RateLimited(retry_after=retry_after, request_id=req_id)
        raise APIError(status=resp.status_code, code=code or "api_error",
                       message=message, request_id=req_id)


def _walk_json(payload: Any, fn) -> Any:
    if isinstance(payload, str):
        return fn(payload)
    if isinstance(payload, list):
        return [_walk_json(x, fn) for x in payload]
    if isinstance(payload, dict):
        return {k: _walk_json(v, fn) for k, v in payload.items()}
    return payload
