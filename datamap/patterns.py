"""Value patterns and validators (section 7 of the new plan).

All regex constants are module-level names ending in ``_RE`` so
``tests/test_regexes_compile.py`` can compile every one of them.
"""

from __future__ import annotations

import datetime as _dt
import ipaddress
import re
from dataclasses import dataclass
from typing import Any

from . import checksums
from .safety import mask_last4

# Compatibility aliases for callers that imported validators from patterns.
verhoeff_valid = checksums.verhoeff_valid
verhoeff_digit = checksums.verhoeff_digit
luhn_valid = checksums.luhn_valid
gstin_check_char = checksums.gstin_check_char
gstin_valid = checksums.gstin_valid

# ---------------------------------------------------------------------------
# Whole-cell patterns (7.1)
# ---------------------------------------------------------------------------
EMAIL_RE = re.compile(
    r"^[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]{1,63}(?:\.[A-Za-z0-9\-]{1,63}){0,8}\.[A-Za-z]{2,24}$",
    re.IGNORECASE,
)
PHONE_IN_RE = re.compile(r"^(?:\+?91|0)?[6-9]\d{9}$")
PAN_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$", re.IGNORECASE)
AADHAAR_RE = re.compile(r"^[2-9]\d{11}$")
CARD_RE = re.compile(r"^\d{13,19}$")
GSTIN_RE = re.compile(
    r"^[0-3][0-9][A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$", re.IGNORECASE
)
PINCODE_RE = re.compile(r"^[1-9][0-9]{5}$")
DATE_ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DATE_DMY_RE = re.compile(r"^\d{2}[/\-]\d{2}[/\-]\d{4}$")
BCRYPT_RE = re.compile(r"^\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}$")
ARGON2_RE = re.compile(
    r"^\$argon2(?:id|i|d)\$v=\d{1,3}\$m=\d{1,10},t=\d{1,3},p=\d{1,3}\$"
    r"[A-Za-z0-9+/.]{8,128}\$[A-Za-z0-9+/.]{16,256}$"
)

# ---------------------------------------------------------------------------
# Find-in-text patterns (7.2)
# ---------------------------------------------------------------------------
PHONE_IN_TEXT_RE = re.compile(
    r"(?<!\d)(?:\+?91[\s\-]?|0)?[6-9]\d{4}[\s\-]?\d{5}(?!\d)"
)
AADHAAR_IN_TEXT_RE = re.compile(
    r"(?<!\d)[2-9]\d{3}[\s\-]?\d{4}[\s\-]?\d{4}(?!\d)"
)
CARD_IN_TEXT_RE = re.compile(r"(?<!\d)(?:\d[\s\-]?){12,18}\d(?!\d)")
GSTIN_IN_TEXT_RE = re.compile(
    r"(?<![A-Za-z0-9])[0-3][0-9][A-Za-z]{5}[0-9]{4}[A-Za-z][1-9A-Za-z][Zz][0-9A-Za-z](?![A-Za-z0-9])"
)
PAN_IN_TEXT_RE = re.compile(
    r"(?<![A-Za-z0-9])[A-Za-z]{5}[0-9]{4}[A-Za-z](?![A-Za-z0-9])"
)
EMAIL_IN_TEXT_RE = re.compile(
    r"(?<![A-Za-z0-9._%+\-])[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]{1,63}"
    r"(?:\.[A-Za-z0-9\-]{1,63}){0,8}\.[A-Za-z]{2,24}(?![A-Za-z0-9\-])",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Match:
    kind: str
    masked: str
    detail: str = ""
    extra: Any = None

    def __str__(self) -> str:
        return self.masked

    @property
    def display(self) -> str:
        return self.masked

    @property
    def value(self) -> str:
        return self.masked


@dataclass(frozen=True)
class TextMatch:
    kind: str
    start: int
    end: int
    masked: str


def _normalise_digits(value: str) -> str:
    return re.sub(r"[\s\-.]", "", str(value).strip())


def _last_ten_indian_mobile(digits: str) -> str | None:
    if len(digits) == 12 and digits.startswith("91"):
        ten = digits[-10:]
    elif len(digits) == 11 and digits.startswith("0"):
        ten = digits[-10:]
    elif len(digits) == 10:
        ten = digits
    else:
        return None
    if not ten or ten[0] not in "6789":
        return None
    if len(set(ten)) == 1:
        return None
    return ten


# ---------------------------------------------------------------------------
# Whole-cell matchers
# ---------------------------------------------------------------------------
def match_email(value: str) -> Match | None:
    s = str(value).strip()
    if EMAIL_RE.fullmatch(s):
        return Match("email", mask_last4(s), "email address pattern")
    return None


def match_phone(value: str) -> Match | None:
    s = _normalise_digits(value)
    if not PHONE_IN_RE.fullmatch(s):
        return None
    ten = _last_ten_indian_mobile(re.sub(r"\D", "", s))
    if ten is None:
        return None
    return Match("phone", mask_last4(value), "Indian mobile number")


def match_pan(value: str) -> Match | None:
    raw = str(value).strip()
    s = raw.upper()
    if not PAN_RE.fullmatch(s):
        return None
    detail = "individual PAN" if len(s) == 10 and s[3] == "P" else "PAN"
    return Match("pan", mask_last4(raw), detail)


def match_aadhaar(value: str) -> Match | None:
    raw = str(value).strip()
    s = _normalise_digits(raw)
    if not AADHAAR_RE.fullmatch(s):
        return None
    if not checksums.verhoeff_valid(s):
        return None
    return Match("aadhaar", mask_last4(raw), "Aadhaar with valid Verhoeff checksum")


def match_card(value: str) -> Match | None:
    raw = str(value).strip()
    s = _normalise_digits(raw)
    if not CARD_RE.fullmatch(s):
        return None
    if len(set(s)) == 1:
        return None
    if not checksums.luhn_valid(s):
        return None
    return Match("card", mask_last4(raw), "card number passing Luhn")


def match_gstin(value: str) -> Match | None:
    raw = str(value).strip()
    s = raw.upper()
    if not GSTIN_RE.fullmatch(s) or not checksums.gstin_valid(s):
        return None
    embedded_pan = s[2:12]
    is_individual = len(embedded_pan) == 10 and embedded_pan[3] == "P"
    detail = (
        "GSTIN with valid check character; embeds individual/proprietorship PAN (4th letter P)"
        if is_individual
        else "GSTIN with valid check character; embeds business PAN (4th letter not P)"
    )
    return Match("gstin", mask_last4(raw), detail, extra=is_individual)


def match_pincode(value: str) -> Match | None:
    s = _normalise_digits(value)
    if PINCODE_RE.fullmatch(s):
        return Match("pincode", mask_last4(value), "PIN code pattern")
    return None


def match_ip(value: str) -> Match | None:
    s = str(value).strip()
    if not s:
        return None
    try:
        addr = ipaddress.ip_address(s)
    except ValueError:
        return None
    return Match("ip", "[ip]", f"IP address (IPv{addr.version})")


def parse_date(value: str, as_of: _dt.date | None = None) -> _dt.date | None:
    s = str(value).strip()
    if DATE_ISO_RE.fullmatch(s):
        y, mo, d = int(s[0:4]), int(s[5:7]), int(s[8:10])
    elif DATE_DMY_RE.fullmatch(s):
        d, mo, y = int(s[0:2]), int(s[3:5]), int(s[6:10])
    else:
        return None
    try:
        parsed = _dt.date(y, mo, d)
    except ValueError:
        return None
    upper = as_of or _dt.date.today()
    if parsed < _dt.date(1900, 1, 1) or parsed > upper:
        return None
    return parsed


def match_date(value: str, as_of: _dt.date | None = None) -> Match | None:
    parsed = parse_date(value, as_of)
    if parsed is None:
        return None
    return Match("date", "[date]", "date value", parsed)


def match_bcrypt(value: str) -> Match | None:
    s = str(value).strip()
    if BCRYPT_RE.fullmatch(s):
        return Match("bcrypt", "[hash]", "bcrypt hash")
    return None


def match_argon2(value: str) -> Match | None:
    s = str(value).strip()
    if ARGON2_RE.fullmatch(s):
        return Match("argon2", "[hash]", "argon2 hash")
    return None


match_mobile = match_phone
match_aadhar = match_aadhaar


# ---------------------------------------------------------------------------
# Find-in-text helpers
# ---------------------------------------------------------------------------
def _validated_phone_span(raw: str) -> bool:
    digits = re.sub(r"\D", "", raw)
    return _last_ten_indian_mobile(digits) is not None


def _iter_phone(text: str) -> list[TextMatch]:
    out: list[TextMatch] = []
    for m in PHONE_IN_TEXT_RE.finditer(text):
        raw = m.group(0)
        if _validated_phone_span(raw):
            out.append(TextMatch("phone", m.start(), m.end(), mask_last4(raw)))
    return out


def _iter_aadhaar(text: str) -> list[TextMatch]:
    out: list[TextMatch] = []
    for m in AADHAAR_IN_TEXT_RE.finditer(text):
        raw = m.group(0)
        digits = re.sub(r"\D", "", raw)
        if (
            len(digits) == 12
            and digits[0] in "23456789"
            and checksums.verhoeff_valid(digits)
        ):
            out.append(TextMatch("aadhaar", m.start(), m.end(), mask_last4(raw)))
    return out


def _iter_card(text: str) -> list[TextMatch]:
    out: list[TextMatch] = []
    for m in CARD_IN_TEXT_RE.finditer(text):
        raw = m.group(0)
        digits = re.sub(r"\D", "", raw)
        if (
            13 <= len(digits) <= 19
            and len(set(digits)) > 1
            and checksums.luhn_valid(digits)
        ):
            out.append(TextMatch("card", m.start(), m.end(), mask_last4(raw)))
    return out


def _iter_pan(text: str) -> list[TextMatch]:
    out: list[TextMatch] = []
    for m in PAN_IN_TEXT_RE.finditer(text):
        raw = m.group(0)
        out.append(TextMatch("pan", m.start(), m.end(), mask_last4(raw)))
    return out


def _iter_gstin(text: str) -> list[TextMatch]:
    out: list[TextMatch] = []
    for m in GSTIN_IN_TEXT_RE.finditer(text):
        raw = m.group(0)
        if checksums.gstin_valid(raw):
            out.append(TextMatch("gstin", m.start(), m.end(), mask_last4(raw)))
    return out


def _iter_email(text: str) -> list[TextMatch]:
    out: list[TextMatch] = []
    for m in EMAIL_IN_TEXT_RE.finditer(text):
        out.append(TextMatch("email", m.start(), m.end(), "[email]"))
    return out


_FINDERS = {
    "card": _iter_card,
    "aadhaar": _iter_aadhaar,
    "gstin": _iter_gstin,
    "pan": _iter_pan,
    "phone": _iter_phone,
    "email": _iter_email,
}


def scan_text_patterns(text: str) -> list[TextMatch]:
    """Find validated patterns in free text without overlapping matches."""
    s = str(text)
    rank = {"gstin": 0, "aadhaar": 1, "card": 2, "pan": 3, "phone": 4, "email": 5}
    all_matches: list[TextMatch] = []
    for finder in _FINDERS.values():
        all_matches.extend(finder(s))
    all_matches.sort(
        key=lambda m: (m.start, rank.get(m.kind, 99), -(m.end - m.start))
    )
    kept: list[TextMatch] = []
    last_end = -1
    for m in all_matches:
        if m.start >= last_end:
            kept.append(m)
            last_end = m.end
    return kept


def redact_patterns_in_text(text: str, mask_fn=mask_last4) -> str:
    """Apply find-in-text patterns in the order required by section 3.2."""
    s = str(text)
    for kind in ("card", "aadhaar", "gstin", "pan", "phone", "email"):
        finder = _FINDERS[kind]
        matches = finder(s)
        if not matches:
            continue
        out: list[str] = []
        cursor = 0
        for m in sorted(matches, key=lambda x: x.start):
            if m.start < cursor:
                continue
            out.append(s[cursor : m.start])
            raw = s[m.start : m.end]
            out.append("[email]" if kind == "email" else mask_fn(raw))
            cursor = m.end
        out.append(s[cursor:])
        s = "".join(out)
    return s


# Leak-gate helpers
def find_unmasked_phone(text: str) -> bool:
    return bool(_iter_phone(text))


def find_unmasked_aadhaar(text: str) -> bool:
    return bool(_iter_aadhaar(text))


def find_unmasked_card(text: str) -> bool:
    return bool(_iter_card(text))


def find_unmasked_pan_or_gstin(text: str) -> bool:
    if any(PAN_IN_TEXT_RE.finditer(text)):
        return True
    if any(GSTIN_IN_TEXT_RE.finditer(text)):
        return True
    return False
