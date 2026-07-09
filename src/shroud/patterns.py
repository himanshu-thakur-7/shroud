"""Reference regex + validator table for the Tier-1 detectors.

This module mirrors the hot-path Rust detectors but stays in pure Python so
customers can audit exactly what will match against their data. The values
here are the ground truth for the SDK's offline fallback; the hosted service
uses the same patterns compiled with ``regex-lite`` for identical semantics.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Optional


# ── validators ─────────────────────────────────────────────────
def _luhn_ok(s: str) -> bool:
    """Luhn checksum for credit-card numbers. `s` may contain spaces/dashes."""
    digits = [int(c) for c in s if c.isdigit()]
    if not 12 <= len(digits) <= 19:
        return False
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def _iban_ok(iban: str) -> bool:
    """ISO 13616 mod-97 checksum."""
    s = iban.replace(" ", "").upper()
    if len(s) < 15 or len(s) > 34:
        return False
    rearranged = s[4:] + s[:4]
    numeric = "".join(str(ord(c) - 55) if c.isalpha() else c for c in rearranged)
    try:
        return int(numeric) % 97 == 1
    except ValueError:
        return False


def _aba_ok(s: str) -> bool:
    """ABA/RTN checksum — nine digits, weighted sum."""
    s = re.sub(r"\D", "", s)
    if len(s) != 9:
        return False
    weights = (3, 7, 1, 3, 7, 1, 3, 7, 1)
    total = sum(int(d) * w for d, w in zip(s, weights))
    return total % 10 == 0


# ── the pattern table ──────────────────────────────────────────
@dataclass(frozen=True)
class Pattern:
    name: str                      # detector id (matches docs/pii-types.md)
    regex: re.Pattern[str]
    placeholder: str
    token_prefix: str
    validator: Optional[Callable[[str], bool]] = None
    fp_rate: float = 0.0           # for detector ordering / logs


PATTERNS: list[Pattern] = [
    Pattern(
        name="EMAIL",
        regex=re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,24}"),
        placeholder="[EMAIL]",
        token_prefix="tok_email_",
        fp_rate=0.00001,
    ),
    Pattern(
        name="PHONE",
        regex=re.compile(
            r"(?:(?:\+?\d{1,3}[\s.-]?)?"          # optional country code
            r"(?:\(\d{2,4}\)|\d{2,4})[\s.-]?"     # area code
            r"\d{3,4}[\s.-]?\d{3,4})"             # subscriber
        ),
        placeholder="[PHONE]",
        token_prefix="tok_phone_",
        fp_rate=0.0004,
    ),
    Pattern(
        name="IP_ADDRESS",
        regex=re.compile(
            r"\b(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}"
            r"(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\b"
        ),
        placeholder="[IP]",
        token_prefix="tok_ip_",
        fp_rate=0.0002,
    ),
    Pattern(
        name="MAC_ADDRESS",
        regex=re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b"),
        placeholder="[MAC]",
        token_prefix="tok_mac_",
    ),
    Pattern(
        name="SSN",
        regex=re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b"),
        placeholder="[SSN]",
        token_prefix="tok_ssn_",
        fp_rate=0.00001,
    ),
    Pattern(
        name="CARD",
        regex=re.compile(r"\b(?:\d[ -]?){13,19}\b"),
        placeholder="[CARD]",
        token_prefix="tok_card_",
        validator=_luhn_ok,
        fp_rate=0.0,
    ),
    Pattern(
        name="IBAN",
        regex=re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9 ]{11,30}\b"),
        placeholder="[IBAN]",
        token_prefix="tok_iban_",
        validator=_iban_ok,
        fp_rate=0.0,
    ),
    Pattern(
        name="ABA_ROUTING",
        regex=re.compile(r"\b\d{9}\b"),
        placeholder="[ABA]",
        token_prefix="tok_aba_",
        validator=_aba_ok,
        fp_rate=0.0002,
    ),
    Pattern(
        name="API_KEY_STRIPE",
        regex=re.compile(r"\bsk_(?:live|test)_[A-Za-z0-9]{24,}\b"),
        placeholder="[STRIPE_KEY]",
        token_prefix="tok_stripe_",
    ),
    Pattern(
        name="API_KEY_OPENAI",
        regex=re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b"),
        placeholder="[OPENAI_KEY]",
        token_prefix="tok_oai_",
    ),
    Pattern(
        name="API_KEY_AWS",
        regex=re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
        placeholder="[AWS_KEY]",
        token_prefix="tok_awskey_",
    ),
    Pattern(
        name="JWT",
        regex=re.compile(r"\beyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b"),
        placeholder="[JWT]",
        token_prefix="tok_jwt_",
        fp_rate=0.0005,
    ),
    Pattern(
        name="MRN",
        # Common patterns: 6-10 digit medical record number, often with a prefix.
        regex=re.compile(r"\bMRN[:\s#-]*(\d{6,10})\b", re.I),
        placeholder="[MRN]",
        token_prefix="tok_mrn_",
        fp_rate=0.009,
    ),
    Pattern(
        name="NPI",
        # 10-digit National Provider Identifier
        regex=re.compile(r"\b\d{10}\b"),
        placeholder="[NPI]",
        token_prefix="tok_npi_",
        fp_rate=0.00001,
    ),
    Pattern(
        name="AMOUNT",
        regex=re.compile(
            r"(?:USD|EUR|GBP|INR|\$|€|£|₹)\s?"
            r"\d{1,3}(?:[,\s]\d{3})*(?:\.\d+)?"
        ),
        placeholder="[AMOUNT]",
        token_prefix="tok_amount_",  # never actually tokenized (see docs)
    ),
]


def by_name(name: str) -> Optional[Pattern]:
    for p in PATTERNS:
        if p.name == name:
            return p
    return None
