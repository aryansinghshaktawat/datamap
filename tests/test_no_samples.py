from __future__ import annotations

from pathlib import Path


def test_missing_samples_folder_runs_with_low_confidence(run, tmp_path):
    missing = tmp_path / "no-such-samples"
    result = run(samples=missing)
    assert result.code == 0
    assert result.row_list
    assert all(row["confidence"] == "low" for row in result.row_list)
    assert all(row["review_status"] == "needs_review" for row in result.row_list)
    review_text = result.review_path.read_text(encoding="utf-8")
    for row in result.row_list:
        heading = f"## {row['table']}.{row['column']}"
        assert heading in review_text, heading
    assert "warning: samples folder not found" in result.stderr


def test_referral_code_no_samples_is_low_and_in_review(run):
    result = run()
    row = result.rows[("users", "referral_code")]
    assert row["confidence"] == "low"
    assert row["review_status"] == "needs_review"
    assert "## users.referral_code" in result.review_path.read_text(encoding="utf-8")
