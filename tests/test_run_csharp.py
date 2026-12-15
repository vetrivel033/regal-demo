import json

from pipeline import paths
from pipeline.run_csharp import run_case_csharp

ANCHOR_I = paths.CASES / "anchor_intersecting_5min.json"


def _fortran(cid):
    return json.loads((paths.OUT_FORTRAN / f"{cid}.json").read_text())


def test_anchor_matches_fortran_on_every_parsed_key(tmp_path):
    r = run_case_csharp(ANCHOR_I, out_dir=tmp_path)
    f = _fortran("anchor_intersecting_5min")
    assert r["exit_code"] == 0
    assert r["outputs"] == f["outputs"]
    assert r["stdout"] == f["stdout"]
    assert r["outputs"]["g1.max_kinematic_error_s"] == 2.0360702


def test_result_shape_matches_fortran_result(tmp_path):
    r = run_case_csharp(ANCHOR_I, out_dir=tmp_path)
    assert set(r) == set(_fortran("anchor_intersecting_5min"))
    assert r["compiler"].startswith(".NET SDK 8.") and ".NET 8." in r["compiler"]
    assert r["substitutions"] == []
    assert json.loads((tmp_path / "anchor_intersecting_5min.json").read_text()) == r


def test_table_overrun_case_fails_cleanly(tmp_path):
    r = run_case_csharp(paths.CASES / "invalid_step_tiny.json", out_dir=tmp_path)
    assert r["exit_code"] == 2
    assert "99" in r["stderr"] and "overruns" in r["stderr"]
    assert r["stdout"] == "" and r["outputs"] == {}


def test_nonfinite_values_are_reproduced(tmp_path):
    r = run_case_csharp(paths.CASES / "invalid_teeth_zero.json", out_dir=tmp_path)
    assert r["outputs"] == _fortran("invalid_teeth_zero")["outputs"]
    assert r["outputs"]["g1.ke[0.0]"] == "NaN"
