"""CSV sample loader (section 6 of PLAN.md)."""

from __future__ import annotations

import csv
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .config import MAX_SAMPLE_FILE_BYTES, MAX_SAMPLE_ROWS
from .model import Column


@dataclass
class SampleData:
    values: dict[tuple[str, str], list[str]] = field(default_factory=dict)
    row_counts: dict[str, int] = field(default_factory=dict)
    table_has_samples: dict[str, bool] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    def get(self, table: str, column: str) -> list[str]:
        return self.values.get((table.lower(), column.lower()), [])

    def has_table_samples(self, table: str) -> bool:
        return self.table_has_samples.get(table.lower(), False)


def _normalise_header(name: str | None) -> str:
    if name is None:
        return ""
    s = str(name).strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ('"', "'"):
        s = s[1:-1].strip()
    return s


def _find_file(samples_dir: Path, table: str) -> Path | None:
    try:
        files = [p for p in samples_dir.iterdir() if p.is_file()]
    except OSError:
        return None
    by_lower = {p.name.lower(): p for p in files}
    table_lower = table.lower()
    exact = by_lower.get(f"{table_lower}.csv")
    if exact is not None:
        return exact
    # Accept <schema>.<table>.csv.
    suffix = f".{table_lower}.csv"
    matches = sorted((p for p in files if p.name.lower().endswith(suffix)), key=lambda p: p.name.lower())
    if matches:
        return matches[0]
    return None


def load_samples(
    samples_dir: Any,
    tables: list[str],
    columns: list[Column],
) -> SampleData:
    data = SampleData()
    root = Path(samples_dir)
    if not root.is_dir():
        return data

    schema_cols: dict[str, dict[str, str]] = {}
    for col in columns:
        schema_cols.setdefault(col.table.lower(), {})[col.name.lower()] = col.name

    for table in tables:
        tkey = table.lower()
        data.row_counts.setdefault(tkey, 0)
        data.table_has_samples.setdefault(tkey, False)
        path = _find_file(root, table)
        if path is None:
            continue
        try:
            size = path.stat().st_size
        except OSError:
            data.warnings.append(f"{path.name}: cannot read file; samples skipped")
            continue
        if size > MAX_SAMPLE_FILE_BYTES:
            data.warnings.append(
                f"{path.name}: file is larger than 2 MB; samples skipped"
            )
            continue
        col_map = schema_cols.get(tkey, {})
        try:
            fh = open(path, "r", encoding="utf-8-sig", newline="")
        except OSError:
            data.warnings.append(f"{path.name}: cannot open file; samples skipped")
            continue
        with fh:
            try:
                reader = csv.DictReader(fh, strict=True)
                fieldnames = reader.fieldnames or []
            except (csv.Error, UnicodeDecodeError):
                data.warnings.append(f"{path.name}:1: could not read CSV header; samples skipped")
                continue
            header_map: list[tuple[str, str | None, str]] = []
            warned_extra: set[str] = set()
            for raw_header in fieldnames:
                norm = _normalise_header(raw_header)
                if norm == "":
                    continue
                schema_col = col_map.get(norm.lower())
                if schema_col is None:
                    if norm.lower() not in warned_extra:
                        data.warnings.append(
                            f"{path.name}: column '{norm}' is not in the schema for table '{table}'"
                        )
                        warned_extra.add(norm.lower())
                header_map.append((raw_header, schema_col, norm))

            rows_read = 0
            last_error_line = -1
            while True:
                try:
                    row = next(reader)
                except StopIteration:
                    break
                except csv.Error:
                    line_no = reader.line_num
                    data.warnings.append(
                        f"{path.name}:{line_no}: skipped malformed CSV row"
                    )
                    if line_no == last_error_line:
                        break
                    last_error_line = line_no
                    continue
                except UnicodeDecodeError:
                    data.warnings.append(f"{path.name}: encoding error; remaining rows skipped")
                    break
                rows_read += 1
                if rows_read > MAX_SAMPLE_ROWS:
                    data.warnings.append(
                        f"{path.name}: more than {MAX_SAMPLE_ROWS} rows; extra rows ignored"
                    )
                    break
                for raw_header, schema_col, _norm in header_map:
                    if schema_col is None:
                        continue
                    cell = row.get(raw_header)
                    if cell is None:
                        continue
                    val = str(cell).strip()
                    if val:
                        key = (tkey, schema_col.lower())
                        data.values.setdefault(key, []).append(val)
            data.row_counts[tkey] = min(rows_read, MAX_SAMPLE_ROWS)
            if rows_read > 0:
                data.table_has_samples[tkey] = True
    return data


def load_extra_csv(
    path: Any, table_name: str | None = None
) -> tuple[str, list[Column], dict[tuple[str, str], list[str]], list[str], int]:
    """Load a spreadsheet-style CSV export as a pseudo-table named sheet:<stem>."""
    p = Path(path)
    table = table_name or f"sheet:{p.stem}"
    warnings: list[str] = []
    values: dict[tuple[str, str], list[str]] = {}
    columns: list[Column] = []
    rows_read = 0
    try:
        size = p.stat().st_size
    except OSError:
        warnings.append(f"{p.name}: cannot read file; samples skipped")
        return table, columns, values, warnings, rows_read
    if size > MAX_SAMPLE_FILE_BYTES:
        warnings.append(f"{p.name}: file is larger than 2 MB; samples skipped")
        return table, columns, values, warnings, rows_read
    try:
        fh = open(p, "r", encoding="utf-8-sig", newline="")
    except OSError:
        warnings.append(f"{p.name}: cannot open file; samples skipped")
        return table, columns, values, warnings, rows_read
    with fh:
        try:
            reader = csv.DictReader(fh, strict=True)
            fieldnames = reader.fieldnames or []
        except (csv.Error, UnicodeDecodeError):
            warnings.append(f"{p.name}:1: could not read CSV header; samples skipped")
            return table, columns, values, warnings, rows_read
        mapping: list[tuple[str, str]] = []
        used: set[str] = set()
        for raw_header in fieldnames:
            norm = _normalise_header(raw_header)
            if not norm:
                continue
            name = norm
            n = 2
            while name.lower() in used:
                name = f"{norm}_{n}"
                n += 1
            used.add(name.lower())
            columns.append(
                Column(
                    table=table,
                    name=name,
                    sql_type="unknown",
                    nullable=True,
                    is_pk=False,
                    fk_target=None,
                    position=len(columns),
                )
            )
            mapping.append((raw_header, name))
        tkey = table.lower()
        last_error_line = -1
        while True:
            try:
                row = next(reader)
            except StopIteration:
                break
            except csv.Error:
                line_no = reader.line_num
                warnings.append(f"{p.name}:{line_no}: skipped malformed CSV row")
                if line_no == last_error_line:
                    break
                last_error_line = line_no
                continue
            except UnicodeDecodeError:
                warnings.append(f"{p.name}: encoding error; remaining rows skipped")
                break
            rows_read += 1
            if rows_read > MAX_SAMPLE_ROWS:
                warnings.append(
                    f"{p.name}: more than {MAX_SAMPLE_ROWS} rows; extra rows ignored"
                )
                break
            for raw_header, col_name in mapping:
                cell = row.get(raw_header)
                if cell is None:
                    continue
                val = str(cell).strip()
                if val:
                    values.setdefault((tkey, col_name.lower()), []).append(val)
    return table, columns, values, warnings, min(rows_read, MAX_SAMPLE_ROWS)
