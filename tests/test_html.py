from __future__ import annotations

import csv
import html as html_lib


def _csv_counts(result):
    total = len(result.row_list)
    personal = sum(1 for r in result.row_list if r["category"] != "not_personal")
    notice = sum(1 for r in result.row_list if r["needs_notice"] == "yes")
    high = sum(1 for r in result.row_list if r["harm_tier"] == "high")
    review = sum(1 for r in result.row_list if r["review_status"] == "needs_review")
    return personal, total, notice, high, review


def test_html_counts_sections_badges_and_escaping(run, tmp_path):
    apply_file = tmp_path / "html-escaping.yml"
    apply_file.write_text(
        """decisions:
  - table: support_tickets
    column: remarks
    personal: "yes"
    category: free_text_pii
    note: "<b>bold</b> note for html escaping test"
    decided_by: aryan
    decided_on: 2026-12-17
""",
        encoding="utf-8",
    )
    result = run(apply=apply_file)
    assert result.code == 0
    html = result.html_path.read_text(encoding="utf-8")
    personal, total, notice, high, review = _csv_counts(result)
    assert f'<div class="label">Personal columns</div><div class="value">{personal} / {total}</div>' in html
    assert f'<div class="label">Needs notice</div><div class="value">{notice}</div>' in html
    assert f'<div class="label">High harm</div><div class="value">{high}</div>' in html
    assert f'<div class="label">Awaiting review</div><div class="value">{review}</div>' in html
    assert html.count('<section class="table-section"') == 6
    for table in ["users", "orders", "payments", "support_tickets", "event_attendees", "audit_log"]:
        assert f'data-table="{table}"' in html
    assert "high-harm-row" in html
    assert "sensitive" in html
    assert "under-18s: verifiable parental consent" in html
    assert "needs review" in html
    assert "high harm is an internal tier, not a legal category" in html.lower()
    # Untrusted note text is escaped.
    assert "<b>bold</b>" not in html
    assert html_lib.escape("<b>bold</b>") in html
    assert "<script" not in html.lower()
    assert "http://" not in html and "https://" not in html
