import pytest

from datamap.checksums import gstin_valid, luhn_valid, verhoeff_valid


def test_verhoeff_published_vector():
    # Worked example on the Verhoeff algorithm's Wikipedia page: the check digit for 236 is 3.
    assert verhoeff_valid("2363")
    assert not verhoeff_valid("2364")


def test_luhn_published_vector():
    # Worked example on the Luhn algorithm's Wikipedia page.
    assert luhn_valid("79927398713")
    assert not luhn_valid("79927398710")


OFFICIAL_GSTIN = "27AAPFU0939F1ZV"  # published GSTIN example used in GST documentation


@pytest.mark.skipif(not OFFICIAL_GSTIN, reason="add a GSTIN from an official source")
def test_gstin_published_vector():
    assert gstin_valid(OFFICIAL_GSTIN)
