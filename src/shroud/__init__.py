"""Shroud — PII redaction & tokenization SDK.

Reference client for the ``api.shroud.dev`` service. Ship faster. Log
everything. Leak nothing.

Quick start:

    from shroud import Client
    s = Client(api_key="sk_live_…")
    print(s.redact("alice@acme.com paid $200"))
    # → "[EMAIL] paid [AMOUNT]"

Read ``docs/sdk-python.md`` for the integration modules (logging, Django,
Sentry, OpenAI wrapper).
"""

from __future__ import annotations

from .client import Client
from .redactor import redact_local
from .errors import (
    APIError,
    InvalidKey,
    OverQuota,
    RateLimited,
    RegionMismatch,
    ShroudError,
)

__version__ = "0.4.2"

__all__ = [
    "Client",
    "redact_local",
    "ShroudError",
    "APIError",
    "InvalidKey",
    "OverQuota",
    "RateLimited",
    "RegionMismatch",
]
