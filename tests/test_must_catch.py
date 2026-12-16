from __future__ import annotations


def test_must_catch_columns_have_personal_category(run):
    result = run()
    assert result.code == 0
    must_catch = [
        ("users", "full_name"),
        ("users", "email"),
        ("users", "contact_no"),
        ("users", "dob"),
        ("users", "address_line"),
        ("users", "pan_no"),
        ("users", "aadhaar_no"),
        ("users", "password_hash"),
        ("payments", "card_number"),
        ("audit_log", "ip_address"),
    ]
    for key in must_catch:
        row = result.rows[key]
        assert row["category"] != "not_personal", key

    # Additional expected classifications from section 13.
    assert result.rows[("users", "full_name")]["category"] == "identifier"
    assert result.rows[("users", "email")]["category"] == "contact"
    assert result.rows[("users", "contact_no")]["category"] == "contact"
    assert result.rows[("users", "contact_no")]["confidence"] == "high"
    assert result.rows[("users", "dob")]["category"] == "identifier"
    assert result.rows[("users", "dob")]["confidence"] == "high"
    assert result.rows[("users", "pan_no")]["category"] == "identifier"
    assert result.rows[("users", "aadhaar_no")]["category"] == "identifier"
    assert result.rows[("users", "aadhaar_no")]["confidence"] == "high"
    assert result.rows[("users", "password_hash")]["category"] == "credential"
    assert result.rows[("payments", "card_number")]["category"] == "financial"
    assert result.rows[("payments", "card_number")]["confidence"] == "high"
    assert result.rows[("event_attendees", "attendee_name")]["category"] == "identifier"
    assert result.rows[("event_attendees", "attendee_name")]["confidence"] == "high"
    assert result.rows[("event_attendees", "guardian_email")]["category"] == "contact"
    assert result.rows[("event_attendees", "medical_notes")]["category"] == "health"
    assert result.rows[("support_tickets", "remarks")]["category"] == "free_text_pii"
    assert result.rows[("support_tickets", "remarks")]["review_status"] == "needs_review"
    assert result.rows[("support_tickets", "remarks")]["confidence"] == "medium"
    assert result.rows[("audit_log", "details")]["category"] == "free_text_pii"
    assert result.rows[("audit_log", "details")]["review_status"] == "needs_review"


def test_children_dob_rule_and_parental_consent(run):
    result = run()
    row = result.rows[("event_attendees", "attendee_dob")]
    assert row["category"] == "children"
    assert row["confidence"] == "high"
    text = (row["notes"] + " " + row["retention_why"]).lower()
    assert "parental consent" in text
    assert "s.9" in row["notes"]
