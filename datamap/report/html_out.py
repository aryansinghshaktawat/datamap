"""Self-contained data-map.html writer (section 12 of PLAN.md)."""

from __future__ import annotations

import html
from pathlib import Path
from typing import Any

from ..classify import MapResult
from ..safety import redact_text

_CATEGORY_LABELS = {
    "not_personal": "Not personal",
    "identifier": "Identifier",
    "contact": "Contact",
    "financial": "Financial",
    "health": "Health",
    "children": "Children",
    "credential": "Credential",
    "free_text_pii": "Free text (PII possible)",
}

_CSS = """
:root {
  --bg: #f6f7f9;
  --card: #ffffff;
  --ink: #1d2433;
  --muted: #5b6475;
  --line: #dfe3ea;
  --accent: #2f5d8a;
  --high-bg: #fff1f0;
  --high-line: #e0a39b;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  padding: 28px;
  background: var(--bg);
  color: var(--ink);
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif;
  line-height: 1.45;
}
h1 { margin: 0 0 6px; font-size: 26px; }
h2 { margin: 28px 0 10px; font-size: 19px; }
h2 .table-meta { color: var(--muted); font-size: 13px; font-weight: 400; margin-left: 8px; }
p { margin: 6px 0; }
.meta { color: var(--muted); font-size: 13px; }
.layout { max-width: 1500px; margin: 0 auto; }
.cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 12px;
  margin: 18px 0;
}
.card {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 12px 14px;
}
.card .label { color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: .04em; }
.card .value { font-size: 24px; font-weight: 700; margin-top: 4px; }
.legend {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 12px 14px;
  margin: 14px 0 8px;
  font-size: 13px;
}
.legend-row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin: 5px 0; }
.badge {
  display: inline-block;
  border-radius: 999px;
  padding: 2px 8px;
  font-size: 11px;
  font-weight: 600;
  border: 1px solid var(--line);
  white-space: nowrap;
}
.cat-not_personal { background: #eef0f3; color: #45505f; }
.cat-identifier { background: #e8f1ff; color: #1f4d8a; }
.cat-contact { background: #e9f7ef; color: #1f6b43; }
.cat-financial { background: #fff4d6; color: #7a5a00; }
.cat-health { background: #ffe8f0; color: #8a1f4d; }
.cat-children { background: #f1e8ff; color: #5a2a8a; }
.cat-credential { background: #ffe9dc; color: #8a3a1f; }
.cat-free_text_pii { background: #e8f7f8; color: #1f6670; }
.harm-high { background: #ffd9d4; color: #8a1f1f; border-color: #e0a39b; }
.harm-standard { background: #fff4d6; color: #7a5a00; }
.harm-none { background: #eef0f3; color: #45505f; }
.badge.sensitive { background: #8a1f1f; color: #fff; border-color: #8a1f1f; }
.badge.children { background: #5a2a8a; color: #fff; border-color: #5a2a8a; }
.badge.review { background: #fff0b3; color: #5c4700; border-color: #d8bc4b; }
.badge.human { background: #1f6b43; color: #fff; border-color: #1f6b43; }
table { width: 100%; border-collapse: collapse; font-size: 12px; background: var(--card); }
th, td { border: 1px solid var(--line); padding: 7px 8px; text-align: left; vertical-align: top; }
th { background: #eceff4; font-size: 11px; text-transform: uppercase; letter-spacing: .03em; }
tr.high-harm-row { background: var(--high-bg); }
td.evidence { min-width: 260px; max-width: 460px; word-wrap: break-word; }
td.status { min-width: 150px; }
.tag { display: inline-block; margin: 2px 4px 2px 0; }
.stale { background: var(--card); border: 1px solid var(--line); border-radius: 8px; padding: 10px 14px; }
footer {
  margin-top: 32px;
  padding: 16px;
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 8px;
  font-size: 13px;
}
footer ul { margin: 8px 0 0 18px; padding: 0; }
code { background: #eef0f3; padding: 1px 4px; border-radius: 4px; }
"""


def _esc(value: Any) -> str:
    return html.escape(redact_text("" if value is None else str(value)), quote=True)


def write_html(result: MapResult, path: Any) -> Path:
    p = Path(path)
    total = len(result.classifications)
    personal = sum(1 for c in result.classifications if c.category != "not_personal")
    needs_notice = sum(1 for c in result.classifications if c.needs_notice == "yes")
    high_harm = sum(1 for c in result.classifications if c.harm_tier == "high")
    awaiting = sum(1 for c in result.classifications if c.review_status == "needs_review")

    parts: list[str] = []
    parts.append("<!DOCTYPE html>")
    parts.append('<html lang="en">')
    parts.append("<head>")
    parts.append('<meta charset="utf-8">')
    parts.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
    parts.append("<title>Datamap — where is the personal data</title>")
    parts.append(f"<style>{_CSS}</style>")
    parts.append("</head>")
    parts.append("<body><div class=\"layout\">")
    parts.append("<h1>Datamap: where is the personal data</h1>")
    parts.append(
        f'<p class="meta">Run date: {_esc(result.as_of.isoformat())} · '
        f"Schema: {_esc(result.schema_name)} · Samples: {_esc(result.samples_name)} · "
        f"Policy: {_esc(result.policy_name)} · Decisions: {_esc(result.decisions_name)}</p>"
    )

    parts.append('<div class="cards">')
    cards = [
        ("Personal columns", f"{personal} / {total}"),
        ("Needs notice", str(needs_notice)),
        ("High harm", str(high_harm)),
        ("Awaiting review", str(awaiting)),
    ]
    for label, value in cards:
        parts.append(
            f'<div class="card"><div class="label">{_esc(label)}</div>'
            f'<div class="value">{_esc(value)}</div></div>'
        )
    parts.append("</div>")

    # Legend
    parts.append('<div class="legend">')
    parts.append('<div class="legend-row"><strong>Categories:</strong>')
    for cat, label in _CATEGORY_LABELS.items():
        parts.append(
            f'<span class="badge cat-{_esc(cat)}">{_esc(label)}</span>'
        )
    parts.append("</div>")
    parts.append(
        '<div class="legend-row"><strong>Harm:</strong> '
        '<span class="badge harm-high">high</span> '
        '<span class="badge harm-standard">standard</span> '
        '<span class="badge harm-none">none</span> '
        '<span class="meta">Confidence: high / medium / low. '
        "High harm is an internal tier, not a legal category.</span></div>"
    )
    parts.append(
        '<div class="legend-row"><strong>Badges:</strong> '
        '<span class="badge sensitive">sensitive</span> '
        '<span class="badge children">under-18s: verifiable parental consent</span> '
        '<span class="badge review">needs review</span></div>'
    )
    parts.append("</div>")

    # Sections per table in schema order.
    for table in result.tables:
        table_classes = [
            c for c in result.classifications
            if c.column.table.lower() == table.lower()
        ]
        personal_count = sum(1 for c in table_classes if c.category != "not_personal")
        parts.append(f'<section class="table-section" data-table="{_esc(table)}">')
        parts.append(
            f"<h2>{_esc(table)}<span class=\"table-meta\">"
            f"{personal_count} personal of {len(table_classes)} columns</span></h2>"
        )
        notes_for_table = getattr(result, "table_notes", {}).get(table, [])
        if notes_for_table:
            for note in notes_for_table:
                parts.append(f'<p class="meta table-note">{_esc(note)}</p>')
        parts.append("<table>")
        parts.append(
            "<thead><tr>"
            "<th>Column</th><th>Type</th><th>Category</th><th>Harm</th>"
            "<th>Confidence</th><th>Notice</th><th>Retention</th>"
            "<th>Evidence</th><th>Status</th>"
            "</tr></thead><tbody>"
        )
        for cls in table_classes:
            row_class = ' class="high-harm-row"' if cls.harm_tier == "high" else ""
            parts.append(f"<tr{row_class}>")
            parts.append(f"<td><code>{_esc(cls.column.name)}</code></td>")
            parts.append(f"<td>{_esc(cls.column.sql_type)}</td>")
            parts.append(
                f'<td><span class="badge cat-{_esc(cls.category)}">'
                f"{_esc(cls.category)}</span></td>"
            )
            harm_badge = f'<span class="badge harm-{_esc(cls.harm_tier)}">{_esc(cls.harm_tier)}</span>'
            if cls.harm_tier == "high":
                harm_badge += ' <span class="badge sensitive tag">sensitive</span>'
            parts.append(f"<td>{harm_badge}</td>")
            parts.append(f"<td>{_esc(cls.confidence)}</td>")
            parts.append(f"<td>{_esc(cls.needs_notice)}</td>")
            retention = _esc(cls.retention_months)
            if cls.retention_why:
                retention += f'<br><span class="meta">{_esc(cls.retention_why)}</span>'
            parts.append(f"<td>{retention}</td>")
            evidence = "; ".join(
                f"{e.rule_id}: {e.detail}" for e in cls.evidence
            )
            parts.append(f'<td class="evidence">{_esc(evidence)}</td>')
            badges: list[str] = []
            badges.append(f'<span class="badge">{_esc(cls.review_status)}</span>')
            if cls.category == "children":
                badges.append(
                    '<span class="badge children tag">'
                    "under-18s: verifiable parental consent</span>"
                )
            if cls.review_status == "needs_review":
                badges.append('<span class="badge review tag">needs review</span>')
            if cls.review_status == "human_decision":
                badges.append('<span class="badge human tag">human decision</span>')
            if cls.notes:
                badges.append(
                    f'<div class="meta">{_esc("; ".join(cls.notes))}</div>'
                )
            parts.append(f'<td class="status">{"".join(badges)}</td>')
            parts.append("</tr>")
        parts.append("</tbody></table>")
        parts.append("</section>")

    # Stale decisions
    if result.stale_decisions:
        parts.append('<section class="stale"><h2>Stale decisions</h2><ul>')
        for dec in result.stale_decisions:
            parts.append(
                f"<li><code>{_esc(dec.table)}.{_esc(dec.column)}</code> — "
                f"decision for a column not present in the schema (not applied).</li>"
            )
        parts.append("</ul></section>")
    elif result.stale_decisions == []:
        parts.append('<section class="stale"><h2>Stale decisions</h2><p>None.</p></section>')

    parts.append("<footer>")
    parts.append("<strong>What this map does not cover</strong>")
    parts.append("<ul>")
    parts.append("<li>A model in the loop: classification is rule-based with review where rules are silent.</li>")
    parts.append("<li>Inputs other than Postgres CREATE TABLE (spreadsheets, the support tool, the inbox).</li>")
    parts.append("<li>ALTER TABLE, schema changes over time, and other SQL dialects.</li>")
    parts.append("<li>Table-level combination analysis (for example city plus name in the same table).</li>")
    parts.append("<li>Multi-column consent tracking.</li>")
    parts.append("</ul>")
    parts.append(
        "<p>Samples are never shown: evidence contains counts, pattern names and "
        "masked last-four characters only.</p>"
    )
    parts.append("</footer>")
    parts.append("</div></body></html>")
    p.write_text("\n".join(parts) + "\n", encoding="utf-8", newline="\n")
    return p
