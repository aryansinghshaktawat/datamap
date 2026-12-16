"""review.md writer (section 11 of PLAN.md)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..classify import MapResult
from ..model import Classification
from ..safety import redact_text


def _safe(value: Any) -> str:
    return redact_text("" if value is None else str(value))


def _review_reason(cls: Classification) -> str:
    if cls.samples_seen == 0:
        return "no samples"
    if cls.category == "free_text_pii":
        return "free text"
    notes_lower = " ".join(cls.notes).lower()
    if "conflict" in notes_lower or "look like" in notes_lower:
        return "conflict"
    has_value = any(e.kind == "value" and e.strength != "against" for e in cls.evidence)
    has_name = any(e.kind == "name" for e in cls.evidence)
    if has_name and not has_value:
        return "name only"
    if "no sample evidence" in notes_lower:
        return "name only"
    return "value evidence only"


def write_review_md(result: MapResult, path: Any) -> Path:
    p = Path(path)
    review_items = [
        c for c in result.classifications if c.review_status == "needs_review"
    ]
    review_items.sort(key=lambda c: (c.column.table.lower(), c.column.name.lower()))

    total = len(result.classifications)
    personal = sum(1 for c in result.classifications if c.category != "not_personal")
    needs_notice = sum(1 for c in result.classifications if c.needs_notice == "yes")
    high_harm = sum(1 for c in result.classifications if c.harm_tier == "high")
    human = sum(1 for c in result.classifications if c.review_status == "human_decision")

    lines: list[str] = []
    lines.append("# Datamap review")
    lines.append("")
    lines.append(f"Run date: {result.as_of.isoformat()}")
    lines.append("")
    lines.append(
        f"Columns: {total}; personal: {personal}; needs notice: {needs_notice}; "
        f"high harm: {high_harm}; awaiting review: {len(review_items)}; "
        f"human decisions: {human}."
    )
    lines.append("")
    lines.append(
        "How to use this file: review each medium- or low-confidence column below, "
        "fill in the ready-to-edit YAML block at the end, save it as a file, and run "
        "the tool with `--apply PATH`. The decision is merged into `decisions.yml` "
        "and survives later runs without `--apply`."
    )
    lines.append("")

    if review_items:
        for cls in review_items:
            col = cls.column
            evidence = "; ".join(
                f"{e.rule_id}: {e.detail}" for e in cls.evidence
            )
            lines.append(f"## {_safe(col.table)}.{_safe(col.name)} ({_safe(col.sql_type)})")
            lines.append("")
            lines.append(f"- Current call: {_safe(cls.category)}, {_safe(cls.confidence)} confidence")
            lines.append(f"- Samples seen: {cls.samples_seen}")
            lines.append(f"- Evidence: {_safe(evidence)}")
            lines.append(f"- Why it is in review: {_safe(_review_reason(cls))}")
            if cls.notes:
                lines.append(f"- Notes: {_safe('; '.join(cls.notes))}")
            lines.append("- Is this column personal data?  [ ] yes   [ ] no")
            lines.append("")
    else:
        lines.append("No columns are awaiting review.")
        lines.append("")

    lines.append("## Ready-to-edit decisions")
    lines.append("")
    lines.append(
        "Replace `personal` with \"yes\" or \"no\"; if yes, use one of the seven "
        "personal categories; add a note of at least 10 characters, `decided_by`, "
        "and `decided_on` (YYYY-MM-DD)."
    )
    lines.append("")
    entries = []
    for cls in review_items:
        entries.append(
            {
                "table": cls.column.table,
                "column": cls.column.name,
                "personal": "?",
                "category": "",
                "note": "",
                "decided_by": "",
                "decided_on": "",
            }
        )
    lines.append("```yaml")
    if entries:
        lines.append("decisions:")
        for entry in entries:
            first = True
            for key in (
                "table",
                "column",
                "personal",
                "category",
                "note",
                "decided_by",
                "decided_on",
            ):
                prefix = "  - " if first else "    "
                first = False
                lines.append(
                    f"{prefix}{key}: {json.dumps(str(entry[key]), ensure_ascii=False)}"
                )
    else:
        lines.append("decisions: []")
    lines.append("```")
    lines.append("")
    lines.append("## Stale decisions")
    lines.append("")
    if result.stale_decisions:
        for dec in result.stale_decisions:
            lines.append(
                f"- `{_safe(dec.table)}.{_safe(dec.column)}` — decision for a column "
                "no longer in the schema (not applied)."
            )
    else:
        lines.append("None.")
    lines.append("")

    p.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return p
