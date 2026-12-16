from __future__ import annotations

from pathlib import Path

import pytest


DECISION_YAML = """decisions:
  - table: support_tickets
    column: remarks
    personal: "yes"
    category: free_text_pii
    note: "Agents paste customer phone numbers into remarks; treat the column as personal."
    decided_by: aryan
    decided_on: 2026-12-17
"""


def test_review_apply_persist_and_stale(run, tmp_path):
    dec_path = tmp_path / "decisions.yml"
    # Run 1: remarks needs review.
    r1 = run(decisions=dec_path)
    assert r1.code == 0
    assert r1.rows[("support_tickets", "remarks")]["review_status"] == "needs_review"

    # Apply a human decision.
    new_file = tmp_path / "new.yml"
    new_file.write_text(DECISION_YAML, encoding="utf-8")
    r2 = run(decisions=dec_path, apply=new_file)
    assert r2.code == 0
    row = r2.rows[("support_tickets", "remarks")]
    assert row["review_status"] == "human_decision"
    assert row["category"] == "free_text_pii"
    assert row["confidence"] == "high"
    assert "H-DECISION" in row["evidence"]
    assert dec_path.exists()
    assert "support_tickets" in dec_path.read_text(encoding="utf-8")
    assert 'sql_type: "text"' in dec_path.read_text(encoding="utf-8")
    assert "## support_tickets.remarks" not in r2.review_path.read_text(encoding="utf-8")

    # Run 2 without --apply keeps the decision.
    r3 = run(decisions=dec_path)
    assert r3.code == 0
    assert r3.rows[("support_tickets", "remarks")]["review_status"] == "human_decision"

    # A decision for a removed column is listed as stale.
    stale_path = tmp_path / "stale-decisions.yml"
    stale_path.write_text(
        """decisions:
  - table: users
    column: removed_col
    personal: "no"
    note: "Column was removed from the schema after the decision."
    decided_by: tester
    decided_on: 2026-12-17
""",
        encoding="utf-8",
    )
    r4 = run(decisions=stale_path)
    assert r4.code == 0
    review_text = r4.review_path.read_text(encoding="utf-8")
    assert "Stale decisions" in review_text
    assert "users.removed_col" in review_text
    assert "users.removed_col" in (r4.stdout + r4.stderr)
    assert ("users", "removed_col") not in r4.rows


@pytest.mark.parametrize(
    "entry",
    [
        # personal "?" is invalid
        """decisions:
  - table: support_tickets
    column: remarks
    personal: "?"
    category: free_text_pii
    note: "Agents paste customer phone numbers into remarks."
    decided_by: aryan
    decided_on: 2026-12-17
""",
        # missing/short note is invalid
        """decisions:
  - table: support_tickets
    column: remarks
    personal: "yes"
    category: free_text_pii
    note: "short"
    decided_by: aryan
    decided_on: 2026-12-17
""",
    ],
)
def test_invalid_creation_decision_exits_2_naming_column(run, tmp_path, entry):
    apply_file = tmp_path / "bad.yml"
    apply_file.write_text(entry, encoding="utf-8")
    dec_path = tmp_path / "decisions-bad.yml"
    result = run(decisions=dec_path, apply=apply_file)
    assert result.code == 2
    combined = result.stdout + result.stderr
    assert "support_tickets.remarks" in combined
    assert not dec_path.exists()
