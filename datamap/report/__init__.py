"""Report orchestration."""

from __future__ import annotations

from pathlib import Path

from ..classify import MapResult
from . import csv_out, html_out, review_md


def write_all(
    result: MapResult, out_dir: Path | str, *, review: bool = True
) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    csv_path = out / "data-map.csv"
    csv_out.write_csv(result, csv_path)
    paths.append(csv_path)
    html_path = out / "data-map.html"
    html_out.write_html(result, html_path)
    paths.append(html_path)
    if review:
        review_path = out / "review.md"
        review_md.write_review_md(result, review_path)
        paths.append(review_path)
    return paths
