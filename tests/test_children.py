from __future__ import annotations


def test_children_rule_and_j8_notes(run):
    result = run()
    dob = result.rows[("event_attendees", "attendee_dob")]
    assert dob["category"] == "children"
    assert dob["confidence"] == "high"
    assert "parental consent" in dob["notes"].lower()
    assert "parental consent" in dob["retention_why"].lower()
    assert result.rows[("users", "dob")]["category"] != "children"

    j8_note = "Table holds data about under-18s; see children note"
    for col in ("attendee_name", "guardian_email", "medical_notes"):
        row = result.rows[("event_attendees", col)]
        assert row["category"] != "not_personal"
        assert j8_note in row["notes"], col
    # Note-only decision keeps each column's own harm/notice values.
    assert result.rows[("event_attendees", "guardian_email")]["harm_tier"] == "standard"
    assert result.rows[("event_attendees", "guardian_email")]["needs_notice"] == "yes"
    # City combination note appears in the city row.
    city = result.rows[("event_attendees", "city")]
    assert "combined with attendee_name" in city["notes"]
    users_city = result.rows[("users", "city")]
    assert "combined with full_name" in users_city["notes"]
