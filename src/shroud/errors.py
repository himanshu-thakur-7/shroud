"""Typed exceptions returned by the Shroud client."""

from __future__ import annotations

from datetime import datetime


class ShroudError(Exception):
    """Base class — every SDK error inherits from this."""


class APIError(ShroudError):
    def __init__(self, status: int, code: str, message: str, request_id: str = "") -> None:
        super().__init__(f"[{status} {code}] {message} (request_id={request_id})")
        self.status = status
        self.code = code
        self.request_id = request_id


class InvalidKey(APIError):
    """401 — missing or malformed bearer, or the key has been rotated."""


class OverQuota(APIError):
    """402 — the workspace has crossed its monthly char cap."""

    def __init__(self, reset_at: datetime, **kw: object) -> None:  # type: ignore[override]
        super().__init__(status=402, code="over_quota",
                         message=f"quota reset at {reset_at.isoformat()}", **kw)  # type: ignore[arg-type]
        self.reset_at = reset_at


class RateLimited(APIError):
    """429 — bucket exhausted; back off ``retry_after`` seconds."""

    def __init__(self, retry_after: float, **kw: object) -> None:  # type: ignore[override]
        super().__init__(status=429, code="rate_limited",
                         message=f"back off {retry_after:.1f}s", **kw)  # type: ignore[arg-type]
        self.retry_after = retry_after


class RegionMismatch(APIError):
    """409 — payload sent to a region the tenant does not permit."""

    def __init__(self, allowed_regions: list[str], **kw: object) -> None:  # type: ignore[override]
        super().__init__(status=409, code="region_mismatch",
                         message=f"allowed regions: {allowed_regions}", **kw)  # type: ignore[arg-type]
        self.allowed_regions = allowed_regions
