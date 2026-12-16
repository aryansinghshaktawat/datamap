from __future__ import annotations


def test_must_not_flag_columns(run):
    result = run()
    never_personal = {"id", "created_at", "updated_at", "order_total", "currency", "status", "stock_qty"}
    checked = 0
    for (table, column), row in result.rows.items():
        if column in never_personal:
            assert row["category"] == "not_personal", (table, column, row["category"])
            checked += 1
    assert checked >= 10
    assert result.rows[("users", "city")]["category"] == "not_personal"
    assert result.rows[("event_attendees", "city")]["category"] == "not_personal"
    assert result.rows[("event_attendees", "city")]["review_status"] == "auto"
    assert result.rows[("users", "city")]["review_status"] == "auto"
    # Other expected not-personal columns from section 13.
    for key in [
        ("event_attendees", "event_code"),
        ("audit_log", "Action"),
        ("payments", "amount"),
        ("payments", "order_id"),
    ]:
        assert result.rows[key]["category"] == "not_personal", key
