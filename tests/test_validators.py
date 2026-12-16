from __future__ import annotations

import datetime as dt

import pytest

from datamap import patterns
from datamap.safety import mask_last4


def test_verhoeff_fixture_values_pass():
    for value in ("3738 8772 9403", "278496506969", "4952-2773-8962"):
        assert patterns.match_aadhaar(value) is not None


def test_verhoeff_single_changed_digit_fails():
    original = "278496506969"
    assert patterns.verhoeff_valid(original)
    changed = original[:-1] + str((int(original[-1]) + 1) % 10)
    assert not patterns.verhoeff_valid(changed)
    assert patterns.match_aadhaar(changed) is None


def test_verhoeff_swapped_adjacent_digits_fail():
    original = "278496506969"
    swapped = original[0] + original[2] + original[1] + original[3:]
    assert not patterns.verhoeff_valid(swapped)
    assert patterns.match_aadhaar(swapped) is None


def test_luhn_test_cards_pass_and_edited_fails():
    cards = ["4111 1111 1111 1111", "5555-5555-5555-4444", "4012888888881881"]
    for card in cards:
        assert patterns.match_card(card) is not None
        assert patterns.luhn_valid(card)
    edited = "4111111111111112"
    assert not patterns.luhn_valid(edited)
    assert patterns.match_card(edited) is None


def test_gstin_fixture_and_published_value_pass():
    assert patterns.gstin_valid("29AAKCB7342R1ZT")
    assert patterns.match_gstin("29AAKCB7342R1ZT") is not None
    # Widely published GSTIN example in GST documentation.
    published = "27AAPFU0939F1ZV"
    assert patterns.gstin_valid(published)
    assert patterns.match_gstin(published) is not None
    wrong = "27AAPFU0939F1ZA"
    if wrong == published:  # pragma: no cover
        wrong = "27AAPFU0939F1ZW"
    assert not patterns.gstin_valid(wrong)
    assert patterns.match_gstin(wrong) is None


def test_pan_regex_and_individual_note():
    m = patterns.match_pan("abqpi4821k")
    assert m is not None
    assert "individual PAN" in m.detail
    assert patterns.match_pan("ABQPA4821K") is not None
    assert patterns.match_pan("ABQPI4821") is None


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


def test_near_misses_do_not_match():
    # 10-digit number starting with 5 is not an Indian mobile.
    assert patterns.match_phone("5123456789") is None
    # all-same digits rejected
    assert patterns.match_phone("9999999999") is None
    # 12-digit Aadhaar failing Verhoeff
    assert patterns.match_aadhaar("373887729404") is None
    # 16-digit card failing Luhn
    assert patterns.match_card("4111111111111112") is None
    # GSTIN with wrong check character
    assert patterns.match_gstin("29AAKCB7342R1ZA") is None
    # PIN code pattern but not 6 digits starting 1-9
    assert patterns.match_pincode("012345") is None
    assert patterns.match_pincode("560034") is not None


def test_dates_and_hashes_and_ip():
    as_of = dt.date(2026, 12, 16)
    assert patterns.match_date("1991-04-17", as_of) is not None
    assert patterns.match_date("17/04/1991", as_of) is not None
    assert patterns.match_date("2099-01-01", as_of) is None
    assert patterns.match_date("not-a-date", as_of) is None
    bcrypt = "$2b$12$" + "." * 53
    assert patterns.match_bcrypt(bcrypt) is not None
    argon = (
        "$argon2id$v=19$m=65536,t=3,p=4$"
        + "A" * 22
        + "$"
        + "B" * 43
    )
    assert patterns.match_argon2(argon) is not None
    assert patterns.match_ip("203.0.113.24") is not None
    assert patterns.match_ip("2001:db8::7") is not None
    assert patterns.match_ip("not-an-ip") is None


def test_mask_last4():
    assert mask_last4("ABQPI4821K") == "…821K"
    assert mask_last4("+91 98450 12345") == "…2345"
    assert mask_last4("4111 1111 1111 1111") == "…1111"
    assert mask_last4("123") == "…***"
    assert mask_last4("1234") == "…****"
    assert mask_last4("12345") == "…2345"
