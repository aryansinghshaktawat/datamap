from __future__ import annotations

import csv
from pathlib import Path


def test_csv_is_excel_safe_and_unicode_round_trips(run, tmp_path):
    apply_file = tmp_path / "unicode-formula.yml"
    apply_file.write_text(
        """decisions:
  - table: support_tickets
    column: remarks
    personal: "yes"
    category: free_text_pii
    note: "परीक्षण टिप्पणी: यह एक सुरक्षित नोट है।"
    decided_by: aryan
    decided_on: 2026-12-17
    retention_months: 6
    retention_why: "=SUM(A1:A2)"
""",
        encoding="utf-8",
    )
    result = run(apply=apply_file)
    assert result.code == 0
    raw = result.csv_path.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")
    lines = raw.splitlines(keepends=True)
    assert lines
    assert all(line.endswith(b"\r\n") for line in lines)

    with open(result.csv_path, "r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh))
    assert all(len(row) == 12 for row in rows)
    dangerous = ("=", "+", "-", "@", "\t", "\r")
    for row in rows:
        for cell in row:
            if cell.startswith(dangerous):
                raise AssertionError(f"unguarded formula cell: {cell[:10]!r}")
    text = result.csv_path.read_text(encoding="utf-8-sig")
    assert "परीक्षण टिप्पणी" in text
    # Formula injection guard adds a leading apostrophe.
    assert "'=SUM(A1:A2)" in text
