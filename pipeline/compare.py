"""Compare Fortran and C# results case by case and write out/validation.json.

compare_case(f, c, tol, comparison=None) -> case record (see README).
Pass rule per output: abs_diff <= abs OR rel_diff <= rel, or exact equality for
"exact" tolerances. Matching non-finite strings ("NaN", "Inf", "-Inf", "OVERFLOW")
pass; a string against a number fails. A key on one side only fails (null value).
Any non-zero `*.unparsed_rows` / `*.duplicate_keys` on either side fails.
"""
import datetime
import json
import math
import re
import subprocess
import sys
from pathlib import Path

from pipeline import paths

CATEGORIES = ("conversion_defect", "numerical_representation", "legacy_defect",
              "incomplete_requirement", "test_environment")
TOLERANCES = Path(__file__).resolve().parent / "tolerances.json"
DISCREPANCIES = Path(__file__).resolve().parent / "discrepancies.json"
OUT_VALIDATION = paths.ROOT / "out" / "validation.json"
_COUNT_SUFFIXES = (".unparsed_rows", ".duplicate_keys")


def exit_class(code) -> str:
    if code == 0:
        return "ok"
    if code == 124:
        return "timeout"
    if code is None or code < 0 or code >= 128:
        return "crash"
    return "error"


def check_discrepancy(d: dict) -> dict:
    if d.get("category") not in CATEGORIES:
        raise ValueError(f"unknown discrepancy category {d.get('category')!r}; allowed: {CATEGORIES}")
    if not d.get("note"):
        raise ValueError("discrepancy needs a note")
    return {"category": d["category"], "note": d["note"]}


def _glob_re(pattern: str):
    return re.compile("^" + ".*".join(re.escape(p) for p in pattern.split("*")) + "$")


def find_tolerance(name: str, tol: dict) -> dict:
    for pattern, spec in tol.items():  # first match wins; file order = specific to general
        if _glob_re(pattern).match(name):
            return spec
    return {"exact": True}


def _tol_view(spec: dict) -> dict:
    return {"exact": True} if spec.get("exact") else {"abs": spec["abs"], "rel": spec["rel"]}


def _compare_value(name, fv, cv, spec):
    rec = {"name": name, "fortran": fv, "csharp": cv, "abs_diff": None, "rel_diff": None,
           "tolerance": _tol_view(spec)}
    if fv is None or cv is None:
        ok = False
    elif isinstance(fv, str) or isinstance(cv, str):
        ok = fv == cv
    else:
        d = abs(fv - cv)
        rec["abs_diff"] = d
        rec["rel_diff"] = d / max(abs(fv), abs(cv)) if max(abs(fv), abs(cv)) > 0 else 0.0
        if spec.get("exact"):
            ok = fv == cv
        else:
            ok = d <= spec["abs"] or rec["rel_diff"] <= spec["rel"]
    if name.endswith(_COUNT_SUFFIXES):
        ok = ok and fv == 0 and cv == 0
    rec["pass"] = bool(ok)
    return rec


def compare_case(f: dict, c: dict, tol: dict, comparison: str = None) -> dict:
    fe, ce = exit_class(f.get("exit_code")), exit_class(c.get("exit_code"))
    rec = {"case_id": f.get("case_id", c.get("case_id")),
           "exit": {"fortran": {"code": f.get("exit_code"), "class": fe},
                    "csharp": {"code": c.get("exit_code"), "class": ce},
                    "match": fe == ce},
           "outputs": []}
    if comparison:
        rec["comparison"] = comparison
    if comparison != "exit_class_only":
        fo, co = f.get("outputs", {}), c.get("outputs", {})
        for name in sorted(set(fo) | set(co)):
            rec["outputs"].append(_compare_value(name, fo.get(name), co.get(name),
                                                 find_tolerance(name, tol)))
    rec["pass"] = rec["exit"]["match"] and all(o["pass"] for o in rec["outputs"])
    return rec


def _env() -> dict:
    return {"fortran_compiler": None, "csharp_compiler": None,
            "os": subprocess.run(["uname", "-sr"], capture_output=True, text=True).stdout.strip(),
            "generated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}


def build_validation(fortran_dir=None, csharp_dir=None, cases_dir=None) -> dict:
    fortran_dir = Path(fortran_dir or paths.OUT_FORTRAN)
    csharp_dir = Path(csharp_dir or paths.OUT_CSHARP)
    cases_dir = Path(cases_dir or paths.CASES)
    tol = json.loads(TOLERANCES.read_text())
    for pattern, spec in tol.items():
        if not spec.get("reason"):
            raise ValueError(f"tolerance {pattern!r} has no reason")
    known = json.loads(DISCREPANCIES.read_text())
    env = _env()
    cases = []
    for cp in sorted(cases_dir.glob("*.json")):
        case = json.loads(cp.read_text())
        cid = case["id"]
        f = json.loads((fortran_dir / f"{cid}.json").read_text())
        c = json.loads((csharp_dir / f"{cid}.json").read_text())
        env["fortran_compiler"] = env["fortran_compiler"] or f["compiler"]
        env["csharp_compiler"] = env["csharp_compiler"] or c["compiler"]
        rec = compare_case(f, c, tol, case.get("comparison"))
        rec["kind"] = case["kind"]
        if rec["pass"]:
            rec["discrepancy"] = None
        elif cid in known:
            rec["discrepancy"] = check_discrepancy(known[cid])
        else:
            raise ValueError(f"case {cid} fails but has no entry in discrepancies.json")
        cases.append(rec)
    passed = sum(1 for r in cases if r["pass"])
    env["counts"] = {"cases": len(cases), "passed": passed, "failed": len(cases) - passed}
    return {"environment": env, "cases": cases}


if __name__ == "__main__":
    v = build_validation()
    OUT_VALIDATION.write_text(json.dumps(v, indent=2) + "\n")
    print(v["environment"]["counts"])
    for r in v["cases"]:
        if not r["pass"]:
            print("FAIL", r["case_id"], r["discrepancy"]["category"])
