from __future__ import annotations

import csv
from pathlib import Path

from datamap import checksums, patterns
from datamap.safety import mask_last4, redact_text, clear_registry

ROOT = Path(__file__).resolve().parents[1]


def _fixture_gstin() -> str:
    with open(
        ROOT / "fixture" / "samples" / "payments.csv",
        encoding="utf-8-sig",
        newline="",
    ) as fh:
        for row in csv.DictReader(fh):
            if row.get("billing_gstin", "").strip():
                return row["billing_gstin"].strip()
    raise AssertionError("fixture has no GSTIN")


def test_phones_in_six_formats():
    formats = [
        "+91 98450 12345",
        "09876501234",
        "7021987654",
        "91-9845012345",
        "+919845012345",
        "98450-12345",
    ]
    for value in formats:
        m = patterns.match_phone(value)
        assert m is not None, value
        assert m.kind == "phone"


def test_pan_and_individual_note():
    m = patterns.match_pan("abqpi4821k")
    assert m is not None
    assert "individual PAN" in m.detail
    assert patterns.match_pan("ABQPI4821") is None


def test_near_misses_do_not_match():
    # 10-digit number starting with 5
    assert patterns.match_phone("5123456789") is None
    # all-same digits
    assert patterns.match_phone("9999999999") is None
    # 12-digit Aadhaar failing Verhoeff
    assert patterns.match_aadhaar("373887729404") is None
    # 16-digit card failing Luhn
    assert patterns.match_card("4111111111111112") is None
    # GSTIN wrong check character
    assert patterns.match_gstin("29AAKCB7342R1ZA") is None
    # all-same card digits
    assert patterns.match_card("0000000000000000") is None
    # PIN code starting with zero
    assert patterns.match_pincode("012345") is None


def test_checksum_helpers_and_fixture_values():
    values = []
    with open(ROOT / "fixture" / "samples" / "users.csv", encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            values.append(row["aadhaar_no"])
            values.append(row["pan_no"])
    for value in values:
        if len("".join(ch for ch in value if ch.isdigit())) == 12:
            digits = "".join(ch for ch in value if ch.isdigit())
            assert checksums.verhoeff_valid(digits)
            assert patterns.match_aadhaar(value) is not None
    for value in ("4111 1111 1111 1111", "5555-5555-5555-4444", "4012888888881881"):
        assert checksums.luhn_valid(value)
        assert patterns.match_card(value) is not None
    gstin = _fixture_gstin()
    assert checksums.gstin_valid(gstin)
    assert patterns.match_gstin(gstin) is not None


def test_mask_last4():
    assert mask_last4("ABQPI4821K") == "…821K"
    assert mask_last4("+91 98450 12345") == "…2345"
    assert mask_last4("123") == "…***"
    assert mask_last4("1234") == "…****"
    assert mask_last4("12345") == "…2345"


def test_redact_text_order_and_no_raw_values():
    clear_registry()
    gstin = _fixture_gstin()
    text = f"call 98201 55678 or mail a.b@example.com; GSTIN {gstin}"
    out = redact_text(text)
    for raw in ("98201 55678", "9820155678", "a.b@example.com", gstin):
        assert raw not in out
    assert "…5678" in out
    assert "[email]" in out
    assert "…" in out
    # Direct patterns: card, Aadhaar, PAN, phone, email, GSTIN
    assert redact_text("4111 1111 1111 1111") == "…1111"
    assert redact_text("ABQPI4821K") == "…821K"
    assert redact_text("me@example.com") == "[email]"
    assert redact_text("call 9845012345") == "call …2345"
