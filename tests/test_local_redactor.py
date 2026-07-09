"""A tiny sanity suite for the local redactor.

Not the hosted-service eval — just enough to prove the reference
implementation matches the docs. Run with `pytest -q tests/`.
"""

from __future__ import annotations

from shroud.redactor import redact_local


def test_email_redacted():
    assert redact_local("hello alice@acme.com") == "hello [EMAIL]"


def test_credit_card_valid_luhn_redacted():
    # a real Luhn-valid Visa test number
    assert "[CARD]" in redact_local("charge on 4111 1111 1111 1111")


def test_credit_card_invalid_luhn_not_labelled_as_card():
    # 13 digits that fail Luhn must NOT be labelled [CARD]. (Another
    # detector — phone / MRN / NPI — may still claim the span, and that's
    # fine; the guarantee is only that we don't misclassify as CARD.)
    assert "[CARD]" not in redact_local("id 1234567890123")


def test_ssn_pattern_redacted():
    assert redact_local("SSN 123-45-6789") == "SSN [SSN]"


def test_stripe_key_redacted():
    key = "sk_live_" + "a" * 32
    assert "[STRIPE_KEY]" in redact_local(f"leaked key {key}")


def test_jwt_redacted():
    jwt = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJqb2UifQ.abcXYZ123"
    assert "[JWT]" in redact_local(f"auth {jwt}")


def test_amount_redacted():
    assert redact_local("total $9,432.10") == "total [AMOUNT]"


def test_multi_type_line():
    line = "user@acme.com paid $200 with 4111 1111 1111 1111"
    out = redact_local(line)
    assert "[EMAIL]" in out
    assert "[AMOUNT]" in out
    assert "[CARD]" in out


def test_tokenize_deterministic():
    a = redact_local("alice@acme.com", mode="tokenize")
    b = redact_local("alice@acme.com", mode="tokenize")
    assert a == b
    assert a.startswith("tok_email_")


def test_skip_types_leaves_amount_alone():
    line = "alice@acme.com paid $200"
    out = redact_local(line, skip_types=["AMOUNT"])
    assert "[EMAIL]" in out
    assert "$200" in out
