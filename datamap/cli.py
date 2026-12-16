"""Command-line interface and orchestration (section 4 of PLAN.md)."""

from __future__ import annotations

import argparse
import datetime as _dt
import sys
import traceback
from pathlib import Path
from typing import Any

from . import __version__, report
from .classify import classify_all
from .config import ALL_CATEGORIES
from .decisions import (
    DecisionError,
    load_decisions,
    merge_decisions,
    write_decisions,
)
from .policy import PolicyError, load_policy
from .safety import (
    LeakGateError,
    clear_console_log,
    clear_registry,
    console_text,
    leak_gate,
    redact_text,
    say,
)
from .samples import SampleData, load_extra_csv, load_samples
from .sqlschema import parse_schema


class UsageError(Exception):
    pass


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # type: ignore[override]
        raise UsageError(message)


def _build_parser() -> argparse.ArgumentParser:
    parser = _ArgumentParser(prog="datamap", description="Map personal data in a Postgres schema")
    parser.add_argument("--version", action="version", version=f"datamap {__version__}")
    sub = parser.add_subparsers(dest="command")
    run = sub.add_parser("run", help="classify a schema using sample CSVs")
    run.add_argument("--schema", required=True, help="path to SQL schema file")
    run.add_argument("--samples", default=None, help="directory of sample CSV files")
    run.add_argument(
        "--decisions", default="./decisions.yml", help="path to decisions.yml"
    )
    run.add_argument("--apply", default=None, help="decisions YAML file to validate and merge")
    run.add_argument("--review", action="store_true", help="also write review.md")
    run.add_argument("--out", default="./datamap-out", help="output directory")
    run.add_argument("--policy", default="./policy.yml", help="path to policy.yml")
    run.add_argument("--as-of", default=None, help="reference date YYYY-MM-DD")
    run.add_argument(
        "--extra-csv",
        action="append",
        default=[],
        help="extra CSV file loaded as pseudo-table sheet:<stem> (repeatable)",
    )
    run.add_argument("--debug", action="store_true", help="show redacted traceback on internal error")
    return parser


def _parse_as_of(raw: str | None) -> _dt.date:
    if raw is None:
        return _dt.date.today()
    try:
        return _dt.date.fromisoformat(raw)
    except ValueError:
        raise UsageError("--as-of must be YYYY-MM-DD")


def _run(args: argparse.Namespace) -> int:
    # Schema
    schema_path = Path(args.schema)
    if not schema_path.is_file():
        say(f"schema: file not found: {schema_path.name}", err=True)
        return 2
    try:
        schema_text = schema_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        say(f"schema: cannot read {schema_path.name}", err=True)
        return 2
    schema = parse_schema(schema_text, filename=schema_path.name)
    for warning in schema.warnings:
        say(warning, err=True)
    if not schema.tables or not schema.columns:
        say(f"{schema_path.name}: no CREATE TABLE statements parsed", err=True)
        return 2

    # Optional extra CSV inputs (spreadsheet-style exports).
    extra_tables: list[str] = []
    extra_values: dict[tuple[str, str], list[str]] = {}
    extra_row_counts: dict[str, int] = {}
    extra_has_samples: dict[str, bool] = {}
    existing_table_lower = {t.lower() for t in schema.tables}
    for raw_path in args.extra_csv or []:
        extra_path = Path(raw_path)
        if not extra_path.is_file():
            say(f"extra csv: file not found: {extra_path.name}", err=True)
            return 2
        base_name = f"sheet:{extra_path.stem}"
        table_name = base_name
        suffix = 2
        while table_name.lower() in existing_table_lower:
            table_name = f"{base_name}_{suffix}"
            suffix += 1
        existing_table_lower.add(table_name.lower())
        table_name, cols, vals, warns, rows = load_extra_csv(
            extra_path, table_name
        )
        for warning in warns:
            say(warning, err=True)
        schema.tables.append(table_name)
        schema.columns.extend(cols)
        extra_tables.append(table_name)
        extra_values.update(vals)
        extra_row_counts[table_name.lower()] = rows
        extra_has_samples[table_name.lower()] = rows > 0

    as_of = _parse_as_of(args.as_of)

    # Policy
    policy_path = Path(args.policy)
    try:
        policy = load_policy(policy_path)
    except PolicyError as exc:
        say(str(exc), err=True)
        return 2
    if policy.unanswered:
        say(f"policy.yml has {policy.unanswered} unanswered fields", err=True)

    # Decisions
    decisions_path = Path(args.decisions)
    try:
        existing_decisions = load_decisions(decisions_path)
    except DecisionError as exc:
        for msg in exc.messages:
            say(msg, err=True)
        return 2
    if args.apply:
        apply_path = Path(args.apply)
        if not apply_path.is_file():
            say(f"decisions: file not found: {apply_path.name}", err=True)
            return 2
        try:
            new_decisions = load_decisions(apply_path, apply_path.name)
        except DecisionError as exc:
            for msg in exc.messages:
                say(msg, err=True)
            return 2
        merged = merge_decisions(existing_decisions, new_decisions, schema.columns)
        try:
            write_decisions(decisions_path, merged)
        except OSError:
            say(f"decisions: cannot write {decisions_path.name}", err=True)
            return 2
        decisions = merged
    else:
        decisions = existing_decisions

    # Samples
    if args.samples is None:
        say("warning: samples folder not found; running without samples", err=True)
        samples = SampleData()
        samples_name = "(none)"
    else:
        samples_path = Path(args.samples)
        if not samples_path.is_dir():
            say("warning: samples folder not found; running without samples", err=True)
            samples = SampleData()
            samples_name = samples_path.name
        else:
            samples = load_samples(samples_path, schema.tables, schema.columns)
            for warning in samples.warnings:
                say(warning, err=True)
            samples_name = samples_path.name

    # Merge extra CSV rows into the sample data.
    for key, vals in extra_values.items():
        samples.values.setdefault(key, []).extend(vals)
    for tname in extra_tables:
        tkey = tname.lower()
        samples.row_counts[tkey] = extra_row_counts.get(tkey, 0)
        samples.table_has_samples[tkey] = extra_has_samples.get(tkey, False)

    # Classify
    result = classify_all(
        schema,
        samples,
        policy,
        decisions,
        as_of,
        schema_name=schema_path.name,
        samples_name=samples_name,
        policy_name=policy_path.name,
        decisions_name=decisions_path.name,
    )

    # Write outputs
    out_path = Path(args.out)
    if out_path.exists() and not out_path.is_dir():
        say(f"--out is not a directory: {out_path.name}", err=True)
        return 2
    try:
        paths = report.write_all(result, out_path, review=args.review)
    except OSError as exc:
        say(f"cannot write outputs: {redact_text(str(exc))}", err=True)
        return 2

    # Summary (5 to 10 lines)
    total = len(result.classifications)
    personal = sum(1 for c in result.classifications if c.category != "not_personal")
    notice = sum(1 for c in result.classifications if c.needs_notice == "yes")
    high = sum(1 for c in result.classifications if c.harm_tier == "high")
    awaiting = sum(1 for c in result.classifications if c.review_status == "needs_review")
    say(
        f"Parsed {len(schema.tables)} tables, {len(schema.columns)} columns "
        f"from {schema_path.name}"
    )
    say(f"Personal columns: {personal} of {total}")
    say(f"Needs notice: {notice}; high harm: {high}")
    say(
        f"Needs review: {awaiting}; decisions applied: {result.applied_decisions}"
    )
    if result.stale_decisions:
        stale_names = ", ".join(
            f"{d.table}.{d.column}" for d in result.stale_decisions
        )
        say(f"Stale decisions: {len(result.stale_decisions)} ({stale_names})")
    else:
        say("Stale decisions: 0")
    for path in paths:
        say(f"Wrote {path}")

    # Leak gate over outputs and all console text.
    try:
        leak_gate(paths, console_text())
    except LeakGateError:
        return 3
    return 0


def main(argv: list[str] | None = None) -> int:
    clear_registry()
    clear_console_log()
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except UsageError as exc:
        say(redact_text(str(exc)), err=True)
        return 2
    except SystemExit as exc:
        code = exc.code
        return int(code) if isinstance(code, int) else (0 if code is None else 2)
    if args.command != "run":
        say("usage: datamap run --schema PATH [options]", err=True)
        return 2
    try:
        return _run(args)
    except UsageError as exc:
        say(redact_text(str(exc)), err=True)
        return 2
    except LeakGateError:
        return 3
    except Exception as exc:  # noqa: BLE001 - last-resort redacted error handling
        say(
            f"datamap: internal error {type(exc).__name__}: {redact_text(str(exc))}",
            err=True,
        )
        if getattr(args, "debug", False):
            for line in traceback.format_exception(type(exc), exc, exc.__traceback__):
                say(redact_text(line), err=True)
        return 4
