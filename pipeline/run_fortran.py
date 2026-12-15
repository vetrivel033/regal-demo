"""Run a case against the original Fortran (NASA CR-4135 Program I).

The program has no READ statements: its inputs are assignment statements in the
main program. For each case we copy the source to build/cases/<id>/, replace only
those documented assignment lines, compile with gfortran and run it.
source/original is never modified.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

from pipeline import paths
from pipeline.parse_output import parse_output

FFLAGS = ["-std=legacy", "-O0"]
RUN_TIMEOUT_S = 60

# Listing defaults (plain units). Inputs equal to these leave the source line untouched.
DEFAULTS = {
    "pn": 10.0, "n1": 20, "rmpg": 2.0, "pressure_angle_deg": 20.0, "coe": 1.01,
    "r": 350.0, "const1": 2.0 * 3.929751681e-4, "nmis": 2, "ng": 2,
    "gammai_min": 5.0, "feei_deg": 1.0,
}


def _f(v: float) -> str:
    """Format as a Fortran REAL*8 literal."""
    v = float(v)
    if v != v or v in (float("inf"), float("-inf")):
        raise ValueError(f"non-finite input {v}")
    s = repr(v)
    if "e" in s:
        return s.replace("e", "D")
    if s.endswith(".0"):
        return s[:-1] + "D0"
    return s + "D0"


# input key -> (Fortran variable regex at line start, builder of the new line)
_RULES = {
    "pn": ("PN", lambda v: f"PN={_f(v)}"),
    "n1": ("N1", lambda v: f"N1={int(v)}"),
    "rmpg": ("RMPG", lambda v: f"RMPG={_f(v)}"),
    "pressure_angle_deg": ("RKSI", lambda v: f"RKSI={_f(v)}*DR"),
    "coe": ("COE", lambda v: f"COE={_f(v)}"),
    "r": ("R", lambda v: f"R={_f(v)}"),
    "const1": ("CONST\\(1\\)", lambda v: f"CONST(1)={_f(v)}"),
    "nmis": ("NMIS", lambda v: f"NMIS={int(v)}"),
    "ng": ("NG", lambda v: f"NG={int(v)}"),
    "gammai_min": ("GAMMAI", lambda v: f"GAMMAI={_f(v)}"),
    "feei_deg": ("FEEI", lambda v: f"FEEI={_f(v)}*DR"),
}
# The input block of the listing (1-based line numbers); nothing outside it is touched.
INPUT_LINES = range(55, 81)


def compiler_string() -> str:
    first = subprocess.run(["gfortran", "--version"], capture_output=True, text=True).stdout.splitlines()[0]
    return f"gfortran: {first}; flags: {' '.join(FFLAGS)}"


def substitute_source(src: str, inputs: dict):
    """Return (new_source, substitutions). Unknown input keys raise KeyError."""
    for k in inputs:
        if k not in _RULES:
            raise KeyError(f"unknown input '{k}'")
    lines = src.split("\n")
    subs = []
    for key, value in inputs.items():
        if key in DEFAULTS and DEFAULTS[key] == value or \
                (key in DEFAULTS and abs(DEFAULTS[key] - value) <= 1e-15 * abs(DEFAULTS[key])):
            continue
        name_re, build = _RULES[key]
        pat = re.compile(rf"^      {name_re}=")
        hits = [i for i in INPUT_LINES if pat.match(lines[i - 1])]
        if len(hits) != 1:
            raise RuntimeError(f"input '{key}': expected 1 assignment line, found {hits}")
        i = hits[0]
        new = "      " + build(value)
        subs.append({"line": i, "original": lines[i - 1], "replaced": new})
        lines[i - 1] = new
    subs.sort(key=lambda s: s["line"])
    return "\n".join(lines), subs


def _text(b) -> str:
    if b is None:
        return ""
    return b.decode("utf-8", "replace") if isinstance(b, bytes) else b


def run_case(case_path: Path, out_dir: Path = None) -> dict:
    case = json.loads(Path(case_path).read_text())
    cid = case["id"]
    out_dir = Path(out_dir) if out_dir else paths.OUT_FORTRAN
    work = paths.BUILD_CASES / cid
    work.mkdir(parents=True, exist_ok=True)
    result = {"case_id": cid, "inputs": case["inputs"], "outputs": {}, "exit_code": None,
              "stderr": "", "compiler": compiler_string(), "substitutions": [], "stdout": ""}
    try:
        new_src, subs = substitute_source(paths.ORIGINAL_SOURCE.read_text(), case["inputs"])
        result["substitutions"] = subs
        src = work / "tca_program1.f"
        src.write_text(new_src)
        exe = work / "tca"
        exe.unlink(missing_ok=True)
        comp = subprocess.run(["gfortran", *FFLAGS, str(src), "-o", str(exe)],
                              capture_output=True, text=True)
        if comp.returncode != 0:
            result["exit_code"] = comp.returncode
            result["stderr"] = "COMPILE FAILED: " + comp.stderr
        else:
            try:
                p = subprocess.run([str(exe)], capture_output=True, timeout=RUN_TIMEOUT_S, cwd=work)
                result["exit_code"] = p.returncode
                result["stdout"] = _text(p.stdout)
                result["stderr"] = _text(p.stderr)
            except subprocess.TimeoutExpired as e:
                result["exit_code"] = 124
                result["stdout"] = _text(e.stdout)
                result["stderr"] = f"TIMEOUT after {RUN_TIMEOUT_S}s"
            result["outputs"] = parse_output(result["stdout"])
    except Exception as e:  # runner must never crash on a bad case
        result["exit_code"] = result["exit_code"] if result["exit_code"] is not None else -1
        result["stderr"] = (result["stderr"] + f"RUNNER ERROR: {type(e).__name__}: {e}").strip()
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{cid}.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result


def run_all(cases_dir: Path = None) -> list:
    return [run_case(p) for p in sorted((cases_dir or paths.CASES).glob("*.json"))]


if __name__ == "__main__":
    targets = [Path(a) for a in sys.argv[1:]]
    res = [run_case(t) for t in targets] if targets else run_all()
    for r in res:
        print(f"{r['case_id']:40s} exit={r['exit_code']} outputs={len(r['outputs'])}")
