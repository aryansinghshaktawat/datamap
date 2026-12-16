"""Load and validate policy.yml (section 10 of the new plan)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .config import ALL_CATEGORIES
from .yamlmini import YamlError, parse

HARM_TIERS = {"high", "standard", "none", "?"}
NEEDS_NOTICE = {"yes", "no", "?"}
J8_MODES = {"note_only", "inherit", "?"}


class PolicyError(Exception):
    pass


@dataclass(frozen=True)
class CategoryPolicy:
    harm_tier: str
    needs_notice: str
    retention_months: str
    retention_why: str


@dataclass
class Policy:
    categories: dict[str, CategoryPolicy]
    children_note: str
    j8_children_table: str
    column_overrides: list[dict[str, str]]
    unanswered: int

    def for_category(self, category: str) -> CategoryPolicy:
        return self.categories[category]

    def overrides_for(self, table: str, column: str) -> dict[str, str]:
        merged: dict[str, str] = {}
        tl, cl = table.lower(), column.lower()
        for item in self.column_overrides:
            if (
                str(item.get("table", "")).lower() == tl
                and str(item.get("column", "")).lower() == cl
            ):
                for key in ("harm_tier", "retention_months", "retention_why"):
                    if key in item and str(item[key]).strip() != "":
                        merged[key] = str(item[key]).strip()
        return merged


def _err(path: Path, line: int | None, message: str) -> PolicyError:
    if line:
        return PolicyError(f"{path.name} line {line}: {message}")
    return PolicyError(f"{path.name}: {message}")


def _find_line(text: str, field: str, category: str | None = None) -> int:
    """Best-effort line lookup for semantic validation errors."""
    lines = text.splitlines()
    if category:
        in_cat = False
        cat_indent = 0
        for idx, line in enumerate(lines, 1):
            code = line.split("#", 1)[0]
            m = re.match(r"^(\s*)([A-Za-z0-9_\-]+)\s*:", code)
            if not m:
                continue
            indent = len(m.group(1))
            key = m.group(2)
            if key == category and indent > 0 and not in_cat:
                in_cat = True
                cat_indent = indent
                if field in ("", category):
                    return idx
                continue
            if in_cat:
                if indent <= cat_indent and key != category:
                    in_cat = False
                    continue
                if indent > cat_indent and key == field:
                    return idx
    for idx, line in enumerate(lines, 1):
        if re.match(rf"^\s*{re.escape(field)}\s*:", line.split("#", 1)[0]):
            return idx
    return 1


def _validate_retention_months(
    path: Path, line: int | None, category: str, value: Any
) -> str:
    if value is None:
        value = ""
    s = str(value).strip()
    if s == "?":
        return "?"
    if s == "":
        if category in ("not_personal", "column_overrides"):
            return ""
        raise _err(
            path,
            line,
            f"{category}.retention_months must be an integer (empty only for not_personal)",
        )
    if s.isdigit():
        return s
    raise _err(path, line, f"{category}.retention_months must be an integer or '?'")


def load_policy(path: Any) -> Policy:
    p = Path(path)
    try:
        text = p.read_text(encoding="utf-8")
    except OSError:
        raise PolicyError(f"{p.name}: cannot read policy file")
    try:
        data = parse(text)
    except YamlError as e:
        raise PolicyError(f"{p.name} {e}")
    if not isinstance(data, dict):
        raise _err(p, 1, "policy must be a mapping")

    unanswered = 0
    categories_raw = data.get("categories")
    if not isinstance(categories_raw, dict):
        raise _err(p, _find_line(text, "categories"), "missing 'categories' mapping")
    cats_line = _find_line(text, "categories")

    categories: dict[str, CategoryPolicy] = {}
    for cat in ALL_CATEGORIES:
        if cat not in categories_raw:
            raise _err(p, cats_line, f"missing category '{cat}'")
        cmap = categories_raw[cat]
        cat_line = _find_line(text, cat, "categories")
        if not isinstance(cmap, dict):
            raise _err(p, cat_line, f"category '{cat}' must be a mapping")
        for field in ("harm_tier", "needs_notice", "retention_months", "retention_why"):
            if field not in cmap:
                raise _err(p, cat_line, f"missing '{cat}.{field}'")
        values: dict[str, str] = {}
        # harm_tier
        line = _find_line(text, "harm_tier", cat)
        harm = str(cmap.get("harm_tier", "")).strip()
        if harm not in HARM_TIERS:
            raise _err(p, line, f"{cat}.harm_tier must be high, standard, none or '?'")
        if harm == "?":
            unanswered += 1
        values["harm_tier"] = harm
        # needs_notice
        line = _find_line(text, "needs_notice", cat)
        needs = str(cmap.get("needs_notice", "")).strip()
        if needs not in NEEDS_NOTICE:
            raise _err(p, line, f"{cat}.needs_notice must be yes, no or '?'")
        if needs == "?":
            unanswered += 1
        values["needs_notice"] = needs
        # retention_months
        line = _find_line(text, "retention_months", cat)
        rm = _validate_retention_months(p, line, cat, cmap.get("retention_months"))
        if rm == "?":
            unanswered += 1
        values["retention_months"] = rm
        # retention_why
        line = _find_line(text, "retention_why", cat)
        rw_raw = cmap.get("retention_why")
        rw = "" if rw_raw is None else str(rw_raw).strip()
        if rw == "?":
            unanswered += 1
        elif not rw:
            raise _err(p, line, f"{cat}.retention_why is required")
        values["retention_why"] = rw
        categories[cat] = CategoryPolicy(**values)

    # children_note
    if "children_note" not in data:
        raise _err(p, 1, "missing 'children_note'")
    cn_line = _find_line(text, "children_note")
    cn_raw = data.get("children_note")
    children_note = "" if cn_raw is None else str(cn_raw).strip()
    if children_note == "?":
        unanswered += 1
    elif not children_note:
        raise _err(p, cn_line, "children_note is required")
    else:
        children_note = str(data.get("children_note"))

    # j8_children_table
    j8_raw = data.get("j8_children_table", "note_only")
    j8 = "note_only" if j8_raw is None else str(j8_raw).strip()
    if j8 not in J8_MODES:
        raise _err(
            p,
            _find_line(text, "j8_children_table"),
            "j8_children_table must be note_only, inherit or '?'",
        )
    if j8 == "?":
        unanswered += 1

    # column_overrides
    overrides: list[dict[str, str]] = []
    raw_overrides = data.get("column_overrides", [])
    if raw_overrides is None:
        raw_overrides = []
    if not isinstance(raw_overrides, list):
        raise _err(
            p,
            _find_line(text, "column_overrides"),
            "column_overrides must be a list",
        )
    ov_line = _find_line(text, "column_overrides")
    for idx, item in enumerate(raw_overrides, start=1):
        if not isinstance(item, dict):
            raise _err(p, ov_line, f"column_overrides entry {idx} must be a mapping")
        if "table" not in item or not str(item.get("table", "")).strip():
            raise _err(p, ov_line, f"column_overrides entry {idx} requires table")
        if "column" not in item or not str(item.get("column", "")).strip():
            raise _err(p, ov_line, f"column_overrides entry {idx} requires column")
        entry: dict[str, str] = {
            "table": str(item["table"]).strip(),
            "column": str(item["column"]).strip(),
        }
        if "harm_tier" in item:
            val = str(item["harm_tier"]).strip()
            if val not in HARM_TIERS:
                raise _err(
                    p,
                    ov_line,
                    f"column_overrides entry {idx}: harm_tier must be high, standard, none or '?'",
                )
            if val == "?":
                unanswered += 1
            entry["harm_tier"] = val
        if "retention_months" in item:
            val = _validate_retention_months(
                p, ov_line, "column_overrides", item["retention_months"]
            )
            if val == "?":
                unanswered += 1
            entry["retention_months"] = val
        if "retention_why" in item:
            val = str(item["retention_why"]).strip()
            if val == "?":
                unanswered += 1
            elif not val:
                raise _err(
                    p, ov_line, f"column_overrides entry {idx}: retention_why is empty"
                )
            entry["retention_why"] = val
        overrides.append(entry)

    return Policy(
        categories=categories,
        children_note=children_note,
        j8_children_table=j8,
        column_overrides=overrides,
        unanswered=unanswered,
    )
