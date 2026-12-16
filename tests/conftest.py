from __future__ import annotations

import csv
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from datamap import cli  # noqa: E402

FIXTURE = ROOT / "fixture"
SCHEMA = FIXTURE / "schema.sql"
SAMPLES = FIXTURE / "samples"
POLICY = ROOT / "policy.yml"


def _read_fixture_csv(name: str) -> list[dict[str, str]]:
    with open(SAMPLES / f"{name}.csv", "r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _collect_raw_identifiers() -> set[str]:
    raw: set[str] = set()
    for row in _read_fixture_csv("users"):
        for col in ("contact_no", "aadhaar_no", "pan_no"):
            val = row.get(col, "").strip()
            if not val:
                continue
            raw.add(val)
            digits = re.sub(r"\D", "", val)
            if digits:
                raw.add(digits)
                if col == "contact_no":
                    raw.add(digits[-10:])
    for row in _read_fixture_csv("payments"):
        for col in ("card_number", "billing_gstin"):
            val = row.get(col, "").strip()
            if not val:
                continue
            raw.add(val)
            digits = re.sub(r"\D", "", val)
            if digits:
                raw.add(digits)
    for row in _read_fixture_csv("support_tickets"):
        remarks = row.get("remarks", "")
        for m in re.finditer(
            r"(?:\+?91[\s\-]?|0)?[6-9]\d{4}[\s\-]?\d{5}", remarks
        ):
            val = m.group(0)
            raw.add(val)
            digits = re.sub(r"\D", "", val)
            raw.add(digits)
            raw.add(digits[-10:])
    return raw


RAW_IDENTIFIERS = _collect_raw_identifiers()


@dataclass
class RunResult:
    code: int
    rows: dict[tuple[str, str], dict[str, str]]
    row_list: list[dict[str, str]]
    stdout: str
    stderr: str
    out: Path
    decisions: Path
    csv_path: Path
    html_path: Path
    review_path: Path


@pytest.fixture
def run(tmp_path, capsys):
    counter = {"n": 0}

    def _run(
        args: list[str] | None = None,
        tmp_out: Path | str | None = None,
        *,
        schema: Path | str = SCHEMA,
        samples: Path | str | None = SAMPLES,
        policy: Path | str = POLICY,
        decisions: Path | str | None = None,
        apply: Path | str | None = None,
        review: bool = True,
    ) -> RunResult:
        counter["n"] += 1
        idx = counter["n"]
        out = Path(tmp_out) if tmp_out is not None else tmp_path / f"out-{idx}"
        dec_path = (
            Path(decisions)
            if decisions is not None
            else tmp_path / f"decisions-{idx}.yml"
        )
        cmd = [
            "run",
            "--schema",
            str(schema),
            "--policy",
            str(policy),
            "--decisions",
            str(dec_path),
            "--as-of",
            "2026-12-16",
            "--out",
            str(out),
        ]
        if samples is not None:
            cmd.extend(["--samples", str(samples)])
        if review:
            cmd.append("--review")
        if apply is not None:
            cmd.extend(["--apply", str(apply)])
        if args:
            cmd.extend(args)
        capsys.readouterr()
        code = cli.main(cmd)
        captured = capsys.readouterr()
        row_list: list[dict[str, str]] = []
        rows: dict[tuple[str, str], dict[str, str]] = {}
        csv_path = out / "data-map.csv"
        if csv_path.exists():
            with open(csv_path, "r", encoding="utf-8-sig", newline="") as fh:
                for row in csv.DictReader(fh):
                    row_list.append(row)
                    rows[(row["table"], row["column"])] = row
        return RunResult(
            code=code,
            rows=rows,
            row_list=row_list,
            stdout=captured.out,
            stderr=captured.err,
            out=out,
            decisions=dec_path,
            csv_path=csv_path,
            html_path=out / "data-map.html",
            review_path=out / "review.md",
        )

    return _run
