from __future__ import annotations

from datamap import report
from datamap.report import html_out


def test_leak_gate_trips_and_deletes_outputs(run, monkeypatch):
    original = html_out.write_html
    raw_phone = "9845012345"

    def bad_write_html(result, path):
        original(result, path)
        p = __import__("pathlib").Path(path)
        p.write_text(p.read_text(encoding="utf-8") + f"\n<!-- {raw_phone} -->\n", encoding="utf-8")
        return p

    monkeypatch.setattr(html_out, "write_html", bad_write_html)
    result = run()
    assert result.code == 3
    assert not result.csv_path.exists()
    assert not result.html_path.exists()
    assert not result.review_path.exists()
    combined = result.stdout + result.stderr
    assert "LEAK GATE" in result.stderr
    assert "outputs removed" in result.stderr
    assert raw_phone not in combined
