"""Reversible tokenization — vault-backed.

The hosted service maintains a per-workspace vault (see
``ARCHITECTURE.md#tokenization-vault``). This module holds the client-side
data structures and the type-preserving token format used by both the
service and the SDK.

Token format::

    tok_<type>_<6-char-alphanumeric>[_<crc4>]

The optional ``crc4`` suffix lets a receiving system reject typos in
copy-paste without a round-trip to the vault.
"""

from __future__ import annotations

import re
import zlib
from dataclasses import dataclass
from typing import Optional


TOKEN_RX = re.compile(
    r"tok_(?P<type>[a-z]{2,10})_(?P<body>[A-Za-z0-9]{6})(?:_(?P<crc>[A-Za-z0-9]{4}))?"
)


@dataclass(frozen=True)
class Token:
    type_: str
    body: str
    crc: Optional[str] = None

    def render(self) -> str:
        if self.crc:
            return f"tok_{self.type_}_{self.body}_{self.crc}"
        return f"tok_{self.type_}_{self.body}"

    @classmethod
    def parse(cls, s: str) -> Optional["Token"]:
        m = TOKEN_RX.fullmatch(s)
        if not m:
            return None
        return cls(type_=m.group("type"), body=m.group("body"), crc=m.group("crc"))

    def crc_ok(self) -> bool:
        if self.crc is None:
            return True
        want = _crc4(f"{self.type_}:{self.body}")
        return want == self.crc


def _crc4(s: str) -> str:
    """4-char alphanumeric CRC — the last 24 bits of CRC32 in base36."""
    val = zlib.crc32(s.encode("utf-8")) & 0xFFFFFF
    return _base36(val)[-4:].rjust(4, "0")


def _base36(n: int) -> str:
    alphabet = "0123456789abcdefghijklmnopqrstuvwxyz"
    if n == 0:
        return "0"
    out: list[str] = []
    while n:
        n, r = divmod(n, 36)
        out.append(alphabet[r])
    return "".join(reversed(out))
