import json
import math

import pytest

from pipeline import paths
from pipeline.run_fortran import run_case, substitute_source

ANCHOR_I = paths.CASES / "anchor_intersecting_5min.json"
ANCHOR_C = paths.CASES / "anchor_crossed_5min.json"


def test_run_case_is_deterministic():
    a = run_case(ANCHOR_I)
    first = (paths.OUT_FORTRAN / "anchor_intersecting_5min.json").read_text()
    b = run_case(ANCHOR_I)
    second = (paths.OUT_FORTRAN / "anchor_intersecting_5min.json").read_text()
    assert a == b
    assert first == second


def test_anchor_values():
    i = run_case(ANCHOR_I)
    c = run_case(ANCHOR_C)
    assert i["exit_code"] == 0 and c["exit_code"] == 0
    assert math.isclose(i["outputs"]["g1.max_kinematic_error_s"], 2.0360702, abs_tol=5e-8)
    assert math.isclose(c["outputs"]["g1.max_kinematic_error_s"], 1.2096720, abs_tol=5e-8)


def test_result_keys_and_substitutions():
    r = run_case(ANCHOR_C)
    for k in ("case_id", "inputs", "outputs", "exit_code", "stderr", "compiler", "substitutions"):
        assert k in r
    assert "gfortran" in r["compiler"] and "-std=legacy" in r["compiler"]
    # Only NMIS differs from the listing
    assert [s["original"].strip() for s in r["substitutions"]] == ["NMIS=2"]
    assert r["substitutions"][0]["replaced"].strip() == "NMIS=1"
    assert r["substitutions"][0]["line"] == 74


def test_original_source_untouched_and_defaults_identical():
    src = paths.ORIGINAL_SOURCE.read_text()
    out, subs = substitute_source(src, json.loads(ANCHOR_I.read_text())["inputs"])
    assert out == src and subs == []


def test_invalid_case_does_not_crash_runner(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"id": "tmp_bad_zero_pitch", "kind": "invalid",
                               "inputs": {"pn": 0.0}, "source_note": "test"}))
    r = run_case(bad, out_dir=tmp_path)
    assert r["case_id"] == "tmp_bad_zero_pitch"
    assert isinstance(r["exit_code"], int)
    assert isinstance(r["stderr"], str)


def test_all_cases_have_valid_shape():
    files = sorted(paths.CASES.glob("*.json"))
    assert 15 <= len(files) <= 30
    kinds = set()
    for f in files:
        d = json.loads(f.read_text())
        assert d["id"] == f.stem
        assert d["kind"] in ("normal", "boundary", "invalid")
        assert d["source_note"]
        kinds.add(d["kind"])
    assert kinds == {"normal", "boundary", "invalid"}
