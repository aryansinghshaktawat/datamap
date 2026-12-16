"""Postgres-flavoured CREATE TABLE parser (section 5 of PLAN.md)."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from .model import Column

CREATE_TABLE_RE = re.compile(
    r'(?is)^\s*CREATE\s+(?:(?:GLOBAL|LOCAL)\s+)?(?:(?:TEMP|TEMPORARY|UNLOGGED)\s+)?TABLE\s+'
    r'(?:IF\s+NOT\s+EXISTS\s+)?'
    r'(?P<name>(?:"[^"]{1,128}"|[A-Za-z_][\w$]{0,62})(?:\.(?:"[^"]{1,128}"|[A-Za-z_][\w$]{0,62}))?)\s*\('
)
HEADER_RE = CREATE_TABLE_RE
CREATE_TABLE_START_RE = re.compile(
    r"^\s*CREATE\s+(?:(?:GLOBAL|LOCAL)\s+)?(?:(?:TEMP|TEMPORARY|UNLOGGED)\s+)?TABLE\b",
    re.IGNORECASE,
)
CONSTRAINT_START_RE = re.compile(
    r"^\s*(?:CONSTRAINT\s+(?:\"[^\"]+\"|[A-Za-z_][\w$]*)\s+)?"
    r"(?:PRIMARY\s+KEY|FOREIGN\s+KEY|UNIQUE|CHECK|EXCLUDE|LIKE)\b",
    re.IGNORECASE,
)
COL_START_RE = re.compile(r'^(?:"((?:[^"]|"")*)"|([A-Za-z_][\w$]*))\s+(.*)$', re.DOTALL)
QUALIFIED_RE = re.compile(r'"([^"]+)"|([A-Za-z_][\w$]*)')
FK_RE = re.compile(
    r'FOREIGN\s+KEY\s*\((?P<cols>[^)]*)\)\s+REFERENCES\s+'
    r'(?P<ref>(?:"[^"]+"|[A-Za-z_][\w$]*)(?:\.(?:"[^"]+"|[A-Za-z_][\w$]*))?)\s*'
    r'\((?P<refcols>[^)]*)\)',
    re.IGNORECASE,
)
INLINE_FK_RE = re.compile(
    r'REFERENCES\s+(?P<ref>(?:"[^"]+"|[A-Za-z_][\w$]*)(?:\.(?:"[^"]+"|[A-Za-z_][\w$]*))?)\s*'
    r'\((?P<refcols>[^)]*)\)',
    re.IGNORECASE,
)
PK_RE = re.compile(r"PRIMARY\s+KEY\s*\((?P<cols>[^)]*)\)", re.IGNORECASE)
CONSTRAINT_KEYWORDS = {
    "NOT",
    "NULL",
    "DEFAULT",
    "PRIMARY",
    "REFERENCES",
    "UNIQUE",
    "CHECK",
    "CONSTRAINT",
    "GENERATED",
    "COLLATE",
}


@dataclass
class SchemaResult:
    tables: list[str]
    columns: list[Column]
    ignored_statements: int
    warnings: list[str]

    def columns_for(self, table: str) -> list[Column]:
        tl = table.lower()
        return [c for c in self.columns if c.table.lower() == tl]


class _ParseError(Exception):
    pass


def _strip_comments(text: str) -> str:
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "'":
            out.append(ch)
            i += 1
            while i < n:
                c = text[i]
                out.append(c)
                if c == "'":
                    if i + 1 < n and text[i + 1] == "'":
                        out.append("'")
                        i += 2
                        continue
                    i += 1
                    break
                i += 1
            continue
        if ch == '"':
            out.append(ch)
            i += 1
            while i < n:
                c = text[i]
                out.append(c)
                if c == '"':
                    if i + 1 < n and text[i + 1] == '"':
                        out.append('"')
                        i += 2
                        continue
                    i += 1
                    break
                i += 1
            continue
        if ch == "-" and i + 1 < n and text[i + 1] == "-":
            i += 2
            while i < n and text[i] not in "\r\n":
                i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i < n:
                if text[i] == "*" and i + 1 < n and text[i + 1] == "/":
                    i += 2
                    break
                if text[i] == "\n":
                    out.append("\n")
                elif text[i] == "\r":
                    out.append("\r")
                i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _split_statements(text: str) -> list[tuple[int, str]]:
    statements: list[tuple[int, str]] = []
    buf: list[str] = []
    line = 1
    stmt_line: int | None = None
    in_single = False
    in_double = False
    depth = 0
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if in_single:
            buf.append(ch)
            if ch == "'":
                if i + 1 < n and text[i + 1] == "'":
                    buf.append("'")
                    i += 2
                    continue
                in_single = False
            if ch == "\n":
                line += 1
            i += 1
            continue
        if in_double:
            buf.append(ch)
            if ch == '"':
                if i + 1 < n and text[i + 1] == '"':
                    buf.append('"')
                    i += 2
                    continue
                in_double = False
            if ch == "\n":
                line += 1
            i += 1
            continue
        if ch == "'":
            if stmt_line is None and "".join(buf).strip() == "":
                stmt_line = line
            in_single = True
            buf.append(ch)
            i += 1
            continue
        if ch == '"':
            if stmt_line is None and "".join(buf).strip() == "":
                stmt_line = line
            in_double = True
            buf.append(ch)
            i += 1
            continue
        if ch == "(":
            if stmt_line is None and "".join(buf).strip() == "":
                stmt_line = line
            depth += 1
            buf.append(ch)
            i += 1
            continue
        if ch == ")":
            depth = max(0, depth - 1)
            buf.append(ch)
            i += 1
            continue
        if ch == ";":
            stmt = "".join(buf)
            if stmt.strip():
                statements.append((stmt_line or line, stmt))
            buf = []
            stmt_line = None
            i += 1
            continue
        if ch == "\n":
            line += 1
        if stmt_line is None and not ch.isspace():
            stmt_line = line
        buf.append(ch)
        i += 1
    stmt = "".join(buf)
    if stmt.strip():
        statements.append((stmt_line or line, stmt))
    return statements


def _unquote_ident(part: str) -> str:
    p = part.strip()
    if len(p) >= 2 and p[0] == '"' and p[-1] == '"':
        return p[1:-1].replace('""', '"')
    return p


def _parse_qualified_name(raw: str) -> list[str]:
    parts: list[str] = []
    for m in QUALIFIED_RE.finditer(raw):
        quoted, bare = m.groups()
        parts.append(quoted if quoted is not None else bare)
    return [p.replace('""', '"') for p in parts]


def normalize_table_name(raw: str) -> str:
    parts = _parse_qualified_name(raw)
    if len(parts) >= 2 and parts[0].lower() == "public":
        parts = parts[1:]
    return ".".join(parts)


def _find_matching_paren(stmt: str, open_idx: int) -> int:
    depth = 0
    in_single = False
    in_double = False
    i = open_idx
    n = len(stmt)
    while i < n:
        ch = stmt[i]
        if in_single:
            if ch == "'":
                if i + 1 < n and stmt[i + 1] == "'":
                    i += 2
                    continue
                in_single = False
            i += 1
            continue
        if in_double:
            if ch == '"':
                if i + 1 < n and stmt[i + 1] == '"':
                    i += 2
                    continue
                in_double = False
            i += 1
            continue
        if ch == "'":
            in_single = True
        elif ch == '"':
            in_double = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _split_top_level(body: str, delimiter: str = ",") -> list[str]:
    items: list[str] = []
    buf: list[str] = []
    depth = 0
    in_single = False
    in_double = False
    i = 0
    n = len(body)
    while i < n:
        ch = body[i]
        if in_single:
            buf.append(ch)
            if ch == "'":
                if i + 1 < n and body[i + 1] == "'":
                    buf.append("'")
                    i += 2
                    continue
                in_single = False
            i += 1
            continue
        if in_double:
            buf.append(ch)
            if ch == '"':
                if i + 1 < n and body[i + 1] == '"':
                    buf.append('"')
                    i += 2
                    continue
                in_double = False
            i += 1
            continue
        if ch == "'":
            in_single = True
            buf.append(ch)
        elif ch == '"':
            in_double = True
            buf.append(ch)
        elif ch == "(":
            depth += 1
            buf.append(ch)
        elif ch == ")":
            depth = max(0, depth - 1)
            buf.append(ch)
        elif ch == delimiter and depth == 0:
            items.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    items.append("".join(buf))
    return [it.strip() for it in items if it.strip()]


def _split_name_list(raw: str) -> list[str]:
    return [
        _unquote_ident(p.strip())
        for p in raw.split(",")
        if p.strip()
    ]


def _first_constraint_keyword(rest: str) -> int | None:
    depth = 0
    in_single = False
    in_double = False
    i = 0
    n = len(rest)
    while i < n:
        ch = rest[i]
        if in_single:
            if ch == "'":
                if i + 1 < n and rest[i + 1] == "'":
                    i += 2
                    continue
                in_single = False
            i += 1
            continue
        if in_double:
            if ch == '"':
                if i + 1 < n and rest[i + 1] == '"':
                    i += 2
                    continue
                in_double = False
            i += 1
            continue
        if ch == "'":
            in_single = True
            i += 1
            continue
        if ch == '"':
            in_double = True
            i += 1
            continue
        if ch == "(":
            depth += 1
            i += 1
            continue
        if ch == ")":
            depth = max(0, depth - 1)
            i += 1
            continue
        if depth == 0 and (ch.isalpha() or ch == "_"):
            j = i
            while j < n and (rest[j].isalnum() or rest[j] in "_$"):
                j += 1
            word = rest[i:j].upper()
            if word in CONSTRAINT_KEYWORDS:
                return i
            i = j
            continue
        i += 1
    return None


def normalize_type(raw: str) -> str:
    t = re.sub(r"\s+", " ", raw.strip().lower())
    t = re.sub(r"\s*\(\s*", "(", t)
    t = re.sub(r"\s*\)", ")", t)
    t = re.sub(r"\s*,\s*", ",", t)
    t = re.sub(r"\s+\[", "[", t)
    return t.strip()


def _parse_column_item(
    item: str, table: str, position: int
) -> tuple[Column, list[tuple[str, str]]]:
    m = COL_START_RE.match(item)
    if not m:
        raise _ParseError("column item")
    quoted, bare, rest = m.groups()
    name = quoted.replace('""', '"') if quoted is not None else bare
    rest = rest.strip()
    if not rest:
        raise _ParseError("missing type")
    idx = _first_constraint_keyword(rest)
    if idx is None:
        type_raw = rest
        constraints = ""
    else:
        type_raw = rest[:idx].strip()
        constraints = rest[idx:].strip()
    if not type_raw:
        raise _ParseError("missing type")
    sql_type = normalize_type(type_raw)
    is_pk = bool(re.search(r"\bPRIMARY\s+KEY\b", constraints, re.IGNORECASE))
    not_null = bool(re.search(r"\bNOT\s+NULL\b", constraints, re.IGNORECASE))
    nullable = not (is_pk or not_null)
    fk_target = None
    fk = INLINE_FK_RE.search(constraints)
    if fk:
        ref_table = normalize_table_name(fk.group("ref"))
        ref_cols = _split_name_list(fk.group("refcols"))
        if ref_cols:
            fk_target = f"{ref_table}.{ref_cols[0]}"
    col = Column(
        table=table,
        name=name,
        sql_type=sql_type,
        nullable=nullable,
        is_pk=is_pk,
        fk_target=fk_target,
        position=position,
    )
    return col, []


def parse_schema(text: str, filename: str = "schema.sql") -> SchemaResult:
    cleaned = _strip_comments(text)
    statements = _split_statements(cleaned)
    tables: list[str] = []
    columns: list[Column] = []
    warnings: list[str] = []
    ignored = 0

    for start_line, stmt in statements:
        header = CREATE_TABLE_RE.match(stmt)
        if not header:
            if CREATE_TABLE_START_RE.match(stmt):
                warnings.append(
                    f"{Path(filename).name} line {start_line}: could not parse CREATE TABLE"
                )
            else:
                ignored += 1
            continue
        table_name = normalize_table_name(header.group("name"))
        open_idx = header.end() - 1
        close_idx = _find_matching_paren(stmt, open_idx)
        if close_idx < 0:
            warnings.append(
                f"{Path(filename).name} line {start_line}: could not parse CREATE TABLE"
            )
            continue
        body = stmt[open_idx + 1 : close_idx]
        try:
            items = _split_top_level(body)
            if not items:
                raise _ParseError("empty table")
            table_cols: list[Column] = []
            table_pk: list[str] = []
            table_fks: list[tuple[str, str]] = []
            for item in items:
                if CONSTRAINT_START_RE.match(item):
                    pk_match = PK_RE.search(item)
                    if pk_match and re.search(r"\bPRIMARY\s+KEY\b", item, re.IGNORECASE):
                        # Only a table-level PRIMARY KEY, not a CHECK mentioning it.
                        if re.match(
                            r"^\s*(?:CONSTRAINT\s+\S+\s+)?PRIMARY\s+KEY\b",
                            item,
                            re.IGNORECASE,
                        ):
                            table_pk.extend(_split_name_list(pk_match.group("cols")))
                    fk_match = FK_RE.search(item)
                    if fk_match:
                        ref_table = normalize_table_name(fk_match.group("ref"))
                        ref_cols = _split_name_list(fk_match.group("refcols"))
                        if ref_cols:
                            fk_target = f"{ref_table}.{ref_cols[0]}"
                            for col_name in _split_name_list(fk_match.group("cols")):
                                table_fks.append((col_name, fk_target))
                    # UNIQUE / CHECK / EXCLUDE / LIKE are recorded only as ignored
                    # table constraints (no column flags needed).
                    continue
                col, _ = _parse_column_item(item, table_name, len(table_cols))
                table_cols.append(col)

            if not table_cols:
                raise _ParseError("no columns")

            # Apply table-level primary key and foreign keys.
            pk_lower = {c.lower() for c in table_pk}
            fk_map: dict[str, str] = {}
            for cname, target in table_fks:
                fk_map.setdefault(cname.lower(), target)
            final_cols: list[Column] = []
            for col in table_cols:
                updates: dict[str, Any] = {}
                if col.name.lower() in pk_lower:
                    updates["is_pk"] = True
                    updates["nullable"] = False
                if col.name.lower() in fk_map and col.fk_target is None:
                    updates["fk_target"] = fk_map[col.name.lower()]
                if updates:
                    col = replace(col, **updates)
                final_cols.append(col)
            if table_name not in tables:
                tables.append(table_name)
            columns.extend(final_cols)
        except _ParseError:
            warnings.append(
                f"{Path(filename).name} line {start_line}: could not parse CREATE TABLE"
            )
            continue

    return SchemaResult(
        tables=tables,
        columns=columns,
        ignored_statements=ignored,
        warnings=warnings,
    )


def parse_file(path: Any) -> SchemaResult:
    p = Path(path)
    text = p.read_text(encoding="utf-8-sig")
    return parse_schema(text, filename=p.name)
