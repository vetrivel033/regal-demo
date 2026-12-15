import json
from pathlib import Path

from pipeline import paths
from pipeline.coverage import collect_coverage, collect_coverage_for_source

FIX = Path(__file__).parent / "fixtures"
ANCHOR = "anchor_intersecting_5min"


def test_coverage_zero_lines_present(tmp_path):
    res = collect_coverage_for_source(FIX / "flow_coverage.f", tmp_path)
    lines = res["lines"]
    assert res["complete"] is True
    assert lines[4] == 1 and lines[5] == 1
    assert lines[6] == 0          # executable, never run: present with count 0
    assert lines[8] == 1          # END
    assert 1 not in lines         # comment is non-executable: omitted


def test_anchor_coverage_maps_to_original_lines():
    lines = collect_coverage(ANCHOR)
    out = json.loads((paths.OUT_COVERAGE / f"{ANCHOR}.json").read_text())
    assert out["complete"] is True
    assert {int(k): v for k, v in out["lines"].items()} == lines
    src = paths.ORIGINAL_SOURCE.read_text().split("\n")
    assert out["total_source_lines"] == len(src) - (1 if src[-1] == "" else 0)
    assert max(lines) <= out["total_source_lines"]
    assert any(c > 0 for c in lines.values())
    assert any(c == 0 for c in lines.values())
    # comment lines never appear
    assert all(not src[n - 1].startswith("C") for n in lines)


def test_crashing_case_does_not_raise():
    lines = collect_coverage("invalid_step_tiny")
    out = json.loads((paths.OUT_COVERAGE / "invalid_step_tiny.json").read_text())
    assert out["complete"] is False
    assert isinstance(lines, dict)
