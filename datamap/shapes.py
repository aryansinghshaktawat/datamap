"""Weak value heuristics (section 9 of PLAN.md)."""

from __future__ import annotations

import datetime as _dt
import re
import unicodedata

from .patterns import parse_date

_ADDRESS_WORD_RE = re.compile(
    r"\b(?:road|street|nagar|sector|flat|apts|lane|cross|house)\b",
    re.IGNORECASE,
)
_HEALTH_WORD_RE = re.compile(
    r"\b(?:allergy|allergies|wheelchair|diabetic|diabetes|asthma|epilepsy|"
    r"medication|medications|pregnant)\b",
    re.IGNORECASE,
)


def looks_like_person_name(value: str) -> bool:
    s = str(value).strip()
    if not s or len(s) > 80:
        return False
    if any(ch.isdigit() for ch in s):
        return False
    if any(ch in s for ch in "@,;:{}[]<>/\\"):
        return False
    words = s.split()
    if not (2 <= len(words) <= 4):
        return False
    for word in words:
        core = word.strip(".'-")
        if not core:
            return False
        non_latin = any(ord(ch) > 127 for ch in core)
        if non_latin:
            for ch in core:
                if unicodedata.category(ch)[0] not in ("L", "M"):
                    return False
        else:
            if not all(ch.isalpha() for ch in core):
                return False
        first = core[0]
        if not (first.isupper() or non_latin):
            return False
    return True


def looks_like_address(value: str) -> bool:
    s = str(value).strip()
    if not s:
        return False
    if s.startswith("{") or s.startswith("["):
        return False
    if any(ch.isdigit() for ch in s) and "," in s:
        return True
    if _ADDRESS_WORD_RE.search(s):
        return True
    return False


def has_health_word(value: str) -> bool:
    return bool(_HEALTH_WORD_RE.search(str(value)))


def dob_date(value: str, as_of: _dt.date | None = None) -> _dt.date | None:
    return parse_date(value, as_of)


def age_on(dob: _dt.date, as_of: _dt.date) -> int:
    return as_of.year - dob.year - (
        (as_of.month, as_of.day) < (dob.month, dob.day)
    )


def is_under_18(value: str, as_of: _dt.date) -> bool:
    d = parse_date(value, as_of)
    if d is None:
        return False
    return age_on(d, as_of) < 18
