"""Local Tier-1 redactor.

Used by the SDK as an offline fallback when the network is down, and as the
reference implementation for the hosted service's Rust hot path. Same
patterns, same validators — the goal is behavioural parity.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .patterns import PATTERNS, Pattern


@dataclass
class Span:
    start: int
    end: int
    name: str
    pattern: Pattern
    match_text: str


def _scan(text: str, allowed: Optional[set[str]] = None,
          denied: Optional[set[str]] = None) -> list[Span]:
    spans: list[Span] = []
    for p in PATTERNS:
        if allowed and p.name not in allowed:
            continue
        if denied and p.name in denied:
            continue
        for m in p.regex.finditer(text):
            if p.validator and not p.validator(m.group(0)):
                continue
            spans.append(Span(m.start(), m.end(), p.name, p, m.group(0)))
    return _reconcile(spans)


def _reconcile(spans: list[Span]) -> list[Span]:
    """Drop shorter spans that overlap a longer one; ties broken by FP rate."""
    spans.sort(key=lambda s: (s.start, -(s.end - s.start), s.pattern.fp_rate))
    picked: list[Span] = []
    last_end = -1
    for s in spans:
        if s.start >= last_end:
            picked.append(s)
            last_end = s.end
    return picked


def redact_local(text: str, *, mode: str = "redact",
                 types: Optional[list[str]] = None,
                 skip_types: Optional[list[str]] = None) -> str:
    """Redact ``text`` using only local Tier-1 patterns.

    ``mode``: ``"redact"`` swaps matches for placeholders (`[EMAIL]`);
    ``"tokenize"`` uses a deterministic short hash suffix. The tokens produced
    here are **not reversible** — a real reversible tokenization requires the
    hosted service (see the tokenization vault section in ARCHITECTURE.md).
    """
    allowed = set(types) if types else None
    denied = set(skip_types) if skip_types else None
    spans = _scan(text, allowed=allowed, denied=denied)

    out: list[str] = []
    cursor = 0
    for s in spans:
        out.append(text[cursor:s.start])
        if mode == "tokenize":
            token = f"{s.pattern.token_prefix}{_short_hash(s.match_text)}"
            out.append(token)
        else:
            out.append(s.pattern.placeholder)
        cursor = s.end
    out.append(text[cursor:])
    return "".join(out)


def _short_hash(s: str) -> str:
    """A deterministic 8-char alphanumeric hash for offline tokenization.

    We intentionally use a truncated non-cryptographic hash so the same
    value in the same request produces the same token — makes local tests
    stable. Real reversible tokens come from the vault; do not rely on this
    for anything security-critical.
    """
    import hashlib
    h = hashlib.sha256(s.encode("utf-8")).hexdigest()
    return h[:6]
