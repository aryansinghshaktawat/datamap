from __future__ import annotations

import shutil

import pytest

from datamap import patterns
from tests.conftest import RAW_IDENTIFIERS


def _assert_no_raw_in(text: str, label: str):
    for raw in RAW_IDENTIFIERS:
        assert raw not in text, f"raw identifier leaked in {label}: {len(raw)} chars"


def test_no_leak_in_outputs_and_console(run):
    result = run()
    assert result.code == 0
    assert result.csv_path.exists()
    assert result.html_path.exists()
    assert result.review_path.exists()
    _assert_no_raw_in(result.csv_path.read_text(encoding="utf-8-sig"), "csv")
    _assert_no_raw_in(result.html_path.read_text(encoding="utf-8"), "html")
    _assert_no_raw_in(result.review_path.read_text(encoding="utf-8"), "review")
    _assert_no_raw_in(result.stdout, "stdout")
    _assert_no_raw_in(result.stderr, "stderr")


def test_exception_message_does_not_leak_aadhaar(run, monkeypatch):
    raw_aadhaar = next(
        v for v in RAW_IDENTIFIERS if len(v) == 12 and v.isdigit() and patterns.verhoeff_valid(v)
    )

    def boom(value):
        raise ValueError(raw_aadhaar)

    monkeypatch.setattr(patterns, "match_aadhaar", boom)
    result = run()
    assert result.code == 4
    combined = result.stdout + result.stderr
    assert "datamap: internal error" in combined
    assert raw_aadhaar not in combined
    _assert_no_raw_in(result.stdout, "stdout")
    _assert_no_raw_in(result.stderr, "stderr")
    assert not result.csv_path.exists()


def test_corrupt_csv_row_with_phone_does_not_leak(run, tmp_path):
    samples = tmp_path / "samples"
    shutil.copytree(
        __import__("pathlib").Path(__file__).resolve().parents[1] / "fixture" / "samples",
        samples,
    )
    # Append a malformed row containing a phone number.
    with open(samples / "support_tickets.csv", "a", encoding="utf-8", newline="") as fh:
        fh.write('9004,1,"unclosed quote 9876501234,open,2026-11-12T10:00:00+05:30,\n')
    result = run(samples=samples)
    # It should either warn and continue or fail cleanly, never print the number.
    combined = result.stdout + result.stderr
    assert "9876501234" not in combined
    if result.code == 0:
        _assert_no_raw_in(result.csv_path.read_text(encoding="utf-8-sig"), "csv")
        _assert_no_raw_in(result.stdout, "stdout")
        _assert_no_raw_in(result.stderr, "stderr")
    else:
        assert result.code in (0, 2)
