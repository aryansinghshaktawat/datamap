from __future__ import annotations

from pathlib import Path

import pytest

from datamap.yamlmini import YamlError, dump_decisions, parse

ROOT = Path(__file__).resolve().parents[1]


def test_parse_policy_template_and_decisions_example():
    policy = parse((ROOT / "policy.yml").read_text(encoding="utf-8"))
    assert isinstance(policy, dict)
    assert "categories" in policy
    assert isinstance(policy["categories"], dict)
    assert policy["categories"]["identifier"]["harm_tier"] in ("high", "standard", "none", "?")
    assert policy["j8_children_table"] in ("note_only", "inherit", "?")

    decisions = parse(
        """decisions:
  - table: "support_tickets"
    column: "remarks"
    personal: "yes"
    category: "free_text_pii"
    note: "Agents paste customer phone numbers into remarks; treat the column as personal."
    decided_by: "aryan"
    decided_on: "2026-12-17"
    sql_type: "text"
"""
    )
    assert decisions["decisions"][0]["table"] == "support_tickets"
    assert decisions["decisions"][0]["personal"] == "yes"
    assert decisions["decisions"][0]["sql_type"] == "text"


def test_dump_decisions_round_trip():
    decisions = [
        {
            "table": "support_tickets",
            "column": "remarks",
            "personal": "yes",
            "category": "free_text_pii",
            "note": "Note with a colon: and a # hash inside quotes.",
            "decided_by": "aryan",
            "decided_on": "2026-12-17",
            "sql_type": "text",
        }
    ]
    text = dump_decisions(decisions)
    assert parse(text) == {"decisions": decisions}
    assert dump_decisions([]).strip() == "decisions: []"


def test_quoted_special_values_and_bare_strings():
    parsed = parse(
        'note: "a: b # c"\n'
        "single: 'it''s fine'\n"
        "flag: no\n"
        'quoted_no: "no"\n'
        "empty_list: []\n"
        "empty_map: {}\n"
    )
    assert parsed["note"] == "a: b # c"
    assert parsed["single"] == "it's fine"
    assert parsed["flag"] == "no"
    assert parsed["quoted_no"] == "no"
    assert parsed["empty_list"] == []
    assert parsed["empty_map"] == {}


def test_tab_indentation_and_duplicate_key_errors():
    with pytest.raises(YamlError) as exc:
        parse("a:\n\tb: 1\n")
    assert "line 2" in str(exc.value)
    with pytest.raises(YamlError) as exc:
        parse("a: 1\na: 2\n")
    assert "line 2" in str(exc.value)
    assert "duplicate" in str(exc.value)
