import pytest

from pipeline.compare import compare_case, check_discrepancy, exit_class

TOL = {
    "*.ke[*]": {"abs": 5e-8, "rel": 1e-9, "reason": "F15.7"},
    "*.working_range_found": {"exact": True, "reason": "flag"},
    "*.unparsed_rows": {"exact": True, "reason": "count"},
    "*": {"exact": True, "reason": "default"},
}


def res(outputs, exit_code=0, cid="c"):
    return {"case_id": cid, "outputs": outputs, "exit_code": exit_code}


def run(f_out, c_out, f_exit=0, c_exit=0, **kw):
    return compare_case(res(f_out, f_exit), res(c_out, c_exit), TOL, **kw)


def only(r):
    return r["outputs"][0]


def test_within_rel_tolerance_passes():
    r = run({"g0.ke[1.0]": 1.0e6}, {"g0.ke[1.0]": 1.0e6 + 1e-4})  # rel 1e-10, abs 1e-4
    assert only(r)["pass"] is True and r["pass"] is True
    assert only(r)["tolerance"] == {"abs": 5e-8, "rel": 1e-9}


def test_outside_tolerance_fails():
    r = run({"g0.ke[1.0]": 1.0}, {"g0.ke[1.0]": 1.001})
    assert only(r)["pass"] is False and r["pass"] is False
    assert only(r)["abs_diff"] == pytest.approx(0.001)


def test_exact_field_requires_equality():
    assert run({"g0.working_range_found": 1.0}, {"g0.working_range_found": 1.0})["pass"] is True
    assert run({"g0.working_range_found": 1.0}, {"g0.working_range_found": 0.0})["pass"] is False


def test_matching_nan_passes():
    r = run({"g0.ke[1.0]": "NaN", "g0.rp[1.0]": "OVERFLOW"}, {"g0.ke[1.0]": "NaN", "g0.rp[1.0]": "OVERFLOW"})
    assert r["pass"] is True


def test_nan_vs_number_fails():
    r = run({"g0.ke[1.0]": "NaN"}, {"g0.ke[1.0]": 0.0})
    assert r["pass"] is False
    assert only(r)["abs_diff"] is None


def test_invalid_case_compares_exit_behavior():
    # both programs reject the input (same non-zero controlled exit class, no output)
    assert run({}, {}, f_exit=2, c_exit=2)["pass"] is True
    # exit class mismatch fails even with identical (empty) outputs
    assert run({}, {}, f_exit=0, c_exit=2)["pass"] is False


def test_key_present_on_one_side_fails_with_null():
    r = run({"g0.ke[1.0]": 1.0, "g0.ke[2.0]": 2.0}, {"g0.ke[1.0]": 1.0})
    missing = [o for o in r["outputs"] if o["name"] == "g0.ke[2.0]"][0]
    assert missing["csharp"] is None and missing["fortran"] == 2.0 and missing["pass"] is False
    assert r["pass"] is False


def test_nonzero_unparsed_count_fails_even_if_both_sides_agree():
    r = run({"g0.unparsed_rows": 1.0}, {"g0.unparsed_rows": 1.0})
    assert r["pass"] is False


def test_exit_class_only_ignores_outputs():
    r = run({"g0.ke[1.0]": 9.9}, {}, f_exit=-11, c_exit=2, comparison="exit_class_only")
    assert r["outputs"] == []
    assert r["comparison"] == "exit_class_only"
    assert r["exit"]["fortran"]["class"] == "crash" and r["exit"]["csharp"]["class"] == "error"
    assert r["pass"] is False


def test_exit_classes():
    assert [exit_class(c) for c in (0, 1, 2, -11, 139, 124)] == ["ok", "error", "error", "crash", "crash", "timeout"]


def test_unknown_category_rejected():
    with pytest.raises(ValueError):
        check_discrepancy({"category": "made_up", "note": "x"})
    for cat in ("conversion_defect", "numerical_representation", "legacy_defect",
                "incomplete_requirement", "test_environment"):
        assert check_discrepancy({"category": cat, "note": "x"})["category"] == cat


def test_real_validation_every_failure_has_discrepancy():
    from pipeline.compare import build_validation
    v = build_validation()
    c = v["environment"]["counts"]
    assert c["cases"] == len(v["cases"]) == c["passed"] + c["failed"]
    for r in v["cases"]:
        assert (r["discrepancy"] is None) == r["pass"]
    assert [r["case_id"] for r in v["cases"] if not r["pass"]] == ["invalid_step_tiny"]
