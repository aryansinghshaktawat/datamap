from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from tests.conftest import ROOT


def test_one_command_produces_all_three_outputs(tmp_path):
    out = tmp_path / "out"
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "datamap",
            "run",
            "--schema",
            "fixture/schema.sql",
            "--samples",
            "fixture/samples",
            "--review",
            "--out",
            str(out),
            "--as-of",
            "2026-12-16",
        ],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert (out / "data-map.csv").is_file()
    assert (out / "data-map.html").is_file()
    assert (out / "review.md").is_file()


def test_rerun_is_deterministic(run, tmp_path):
    decisions = tmp_path / "decisions.yml"
    r1 = run(decisions=decisions)
    r2 = run(decisions=decisions)
    assert r1.code == 0
    assert r2.code == 0
    assert r1.csv_path.read_bytes() == r2.csv_path.read_bytes()
    assert r1.html_path.read_text(encoding="utf-8") == r2.html_path.read_text(encoding="utf-8")
    assert r1.review_path.read_text(encoding="utf-8") == r2.review_path.read_text(encoding="utf-8")
