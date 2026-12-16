"""data-map.csv writer (section 12 of PLAN.md)."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from ..classify import MapResult
from ..safety import redact_text

HEADER = [
    "table",
    "column",
    "sql_type",
    "category",
    "harm_tier",
    "evidence",
    "confidence",
    "needs_notice",
    "retention_months",
    "retention_why",
    "review_status",
    "notes",
]

_DANGEROUS_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _cell(value: Any) -> str:
    s = redact_text("" if value is None else str(value))
    if s.startswith(_DANGEROUS_PREFIXES):
        s = "'" + s
    s = s.replace("\r\n", " ").replace("\r", " ").replace("\n", " ")
    return s


def write_csv(result: MapResult, path: Any) -> Path:
    p = Path(path)
    rows: list[list[str]] = [HEADER]
    for cls in result.classifications:
        evidence = "; ".join(
            f"{e.rule_id}: {e.detail}" for e in cls.evidence
        )
        notes = "; ".join(cls.notes)
        row = [
            cls.column.table,
            cls.column.name,
            cls.column.sql_type,
            cls.category,
            cls.harm_tier,
            evidence,
            cls.confidence,
            cls.needs_notice,
            cls.retention_months,
            cls.retention_why,
            cls.review_status,
            notes,
        ]
        rows.append([_cell(v) for v in row])

    with open(p, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\r\n", quoting=csv.QUOTE_MINIMAL)
        writer.writerows(rows)
    return p
