"""Human review decisions: validation, persistence, merging (section 11)."""

from __future__ import annotations

import datetime as _dt
from dataclasses import replace
from pathlib import Path
from typing import Any

from .config import ALL_CATEGORIES, PERSONAL_CATEGORIES
from .model import Column, Decision
from .safety import redact_text
from .yamlmini import YamlError, dump_decisions, parse


class DecisionError(Exception):
    def __init__(self, messages: list[str]):
        self.messages = messages
        super().__init__("\n".join(messages))


def _parse_decision_item(
    idx: int, item: Any, source: str
) -> tuple[Decision | None, list[str]]:
    errors: list[str] = []
    if not isinstance(item, dict):
        return None, [f"{source}: entry {idx}: expected a mapping"]
    table = str(item.get("table", "")).strip()
    column = str(item.get("column", "")).strip()
    name = f"{table}.{column}" if table and column else f"entry {idx}"
    if not table:
        errors.append(f"{source}: {name}: table is required")
    if not column:
        errors.append(f"{source}: {name}: column is required")
    personal_raw = item.get("personal")
    personal = "" if personal_raw is None else str(personal_raw).strip()
    if personal not in ("yes", "no"):
        errors.append(f"{source}: {name}: personal must be \"yes\" or \"no\"")
    category = str(item.get("category", "") or "").strip()
    if personal == "yes":
        if not category:
            errors.append(f"{source}: {name}: category is required when personal is \"yes\"")
        elif category not in PERSONAL_CATEGORIES:
            errors.append(
                f"{source}: {name}: category must be one of {', '.join(PERSONAL_CATEGORIES)}"
            )
    elif category and category not in ALL_CATEGORIES:
        errors.append(f"{source}: {name}: category is not a known category")
    note = str(item.get("note", "") or "").strip()
    if len(note) < 10:
        errors.append(
            f"{source}: {name}: note is required and must be at least 10 characters"
        )
    decided_by = str(item.get("decided_by", "") or "").strip()
    if not decided_by:
        errors.append(f"{source}: {name}: decided_by is required")
    decided_on = str(item.get("decided_on", "") or "").strip()
    if not decided_on:
        errors.append(f"{source}: {name}: decided_on is required")
    else:
        try:
            _dt.date.fromisoformat(decided_on)
        except ValueError:
            errors.append(f"{source}: {name}: decided_on must be an ISO date (YYYY-MM-DD)")
    sql_type_raw = item.get("sql_type")
    sql_type = None
    if sql_type_raw is not None and str(sql_type_raw).strip() != "":
        sql_type = str(sql_type_raw).strip()
    retention_months = None
    if "retention_months" in item and str(item.get("retention_months", "") or "").strip() != "":
        rm = str(item["retention_months"]).strip()
        if not rm.isdigit():
            errors.append(f"{source}: {name}: retention_months must be an integer")
        else:
            retention_months = rm
    retention_why = None
    if "retention_why" in item:
        rw = str(item.get("retention_why", "") or "").strip()
        if rw:
            retention_why = rw

    if errors:
        return None, errors
    decision = Decision(
        table=table,
        column=column,
        personal=personal,
        category=category,
        note=note,
        decided_by=decided_by,
        decided_on=decided_on,
        sql_type=sql_type,
        retention_months=retention_months,
        retention_why=retention_why,
    )
    return decision, []


def parse_decisions_text(text: str, source: str = "decisions.yml") -> list[Decision]:
    try:
        data = parse(text)
    except YamlError as e:
        raise DecisionError([f"{source} {e}"])
    if not isinstance(data, dict):
        raise DecisionError([f"{source}: decisions file must be a mapping"])
    if "decisions" not in data:
        raise DecisionError([f"{source}: missing 'decisions' list"])
    raw_list = data.get("decisions")
    if raw_list is None:
        raw_list = []
    if not isinstance(raw_list, list):
        raise DecisionError([f"{source}: 'decisions' must be a list"])
    decisions: list[Decision] = []
    all_errors: list[str] = []
    for idx, item in enumerate(raw_list, start=1):
        dec, errors = _parse_decision_item(idx, item, source)
        all_errors.extend(errors)
        if dec is not None:
            decisions.append(dec)
    if all_errors:
        raise DecisionError(all_errors)
    return decisions


def load_decisions(path: Any, source: str | None = None) -> list[Decision]:
    p = Path(path)
    if not p.exists():
        return []
    try:
        text = p.read_text(encoding="utf-8")
    except OSError:
        raise DecisionError([f"{source or p.name}: cannot read decisions file"])
    return parse_decisions_text(text, source or p.name)


def decision_map(decisions: list[Decision]) -> dict[tuple[str, str], Decision]:
    out: dict[tuple[str, str], Decision] = {}
    for dec in decisions:
        out[(dec.table.lower(), dec.column.lower())] = dec
    return out


def merge_decisions(
    existing: list[Decision],
    new: list[Decision],
    columns: list[Column],
) -> list[Decision]:
    merged = decision_map(existing)
    for dec in new:
        merged[(dec.table.lower(), dec.column.lower())] = replace(dec)
    col_types = {
        (c.table.lower(), c.name.lower()): c.sql_type for c in columns
    }
    result = list(merged.values())
    for dec in result:
        key = (dec.table.lower(), dec.column.lower())
        if key in col_types:
            dec.sql_type = col_types[key]
        if dec.note:
            dec.note = redact_text(dec.note)
        if dec.retention_why:
            dec.retention_why = redact_text(dec.retention_why)
    result.sort(key=lambda d: (d.table.lower(), d.column.lower()))
    return result


def _decision_to_dict(dec: Decision) -> dict[str, Any]:
    d: dict[str, Any] = {
        "table": dec.table,
        "column": dec.column,
        "personal": dec.personal,
    }
    if dec.category:
        d["category"] = dec.category
    d["note"] = dec.note
    d["decided_by"] = dec.decided_by
    d["decided_on"] = dec.decided_on
    if dec.sql_type:
        d["sql_type"] = dec.sql_type
    if dec.retention_months:
        d["retention_months"] = dec.retention_months
    if dec.retention_why:
        d["retention_why"] = dec.retention_why
    return d


def write_decisions(path: Any, decisions: list[Decision]) -> None:
    p = Path(path)
    if p.parent and not p.parent.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
    if not decisions:
        p.write_text("decisions: []\n", encoding="utf-8", newline="\n")
        return
    p.write_text(
        dump_decisions([_decision_to_dict(d) for d in decisions]),
        encoding="utf-8",
        newline="\n",
    )
