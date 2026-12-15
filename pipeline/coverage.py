"""Line-execution evidence via gfortran --coverage + gcov.

Per case: reuse run_fortran.substitute_source to generate the case source, compile it
with --coverage, run it, run gcov (JSON), map to source line numbers. Substitution never
changes the line count, which is asserted. Output: out/coverage/<case_id>.json.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from pipeline import paths
from pipeline.run_fortran import RUN_TIMEOUT_S, substitute_source

SRC_NAME = "tca_program1.f"


def _run_gcov(work: Path, src_name: str) -> dict:
    """Return {line: count} for executable lines of src_name (empty if gcov yields nothing)."""
    notes = sorted(work.glob("*.gcda")) or sorted(work.glob("*.gcno"))
    if not notes:
        return {}
    p = subprocess.run(["gcov", "--json-format", "--stdout", notes[0].name],
                       capture_output=True, cwd=work)
    lines = {}
    for chunk in p.stdout.decode("utf-8", "replace").splitlines():
        if not chunk.startswith("{"):
            continue
        data = json.loads(chunk)
        for f in data.get("files", []):
            if Path(f["file"]).name != src_name:
                continue
            for ln in f["lines"]:
                n = ln["line_number"]
                lines[n] = max(lines.get(n, 0), ln["count"])
    return lines


def collect_coverage_for_source(src_path: Path, work: Path, timeout: int = RUN_TIMEOUT_S) -> dict:
    """Build src_path with --coverage in `work`, run, gcov. Never raises on program failure.

    Returns {"file", "lines": {line: count}, "complete": bool, "exit_code": int|None}.
    lines holds executable lines only (count 0 = never run); comments/declarations are omitted.
    """
    work = Path(work)
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    src = work / src_path.name
    shutil.copy(src_path, src)
    exe = work / "cov_exe"
    res = {"file": src_path.name, "lines": {}, "complete": False, "exit_code": None}
    comp = subprocess.run(["gfortran", "-std=legacy", "-O0", "--coverage", src.name, "-o", exe.name],
                          capture_output=True, text=True, cwd=work)
    if comp.returncode != 0:
        res["error"] = "COMPILE FAILED: " + comp.stderr
        return res
    try:
        p = subprocess.run([str(exe)], capture_output=True, timeout=timeout, cwd=work)
        res["exit_code"] = p.returncode
    except subprocess.TimeoutExpired:
        res["exit_code"] = 124
    has_gcda = any(work.glob("*.gcda"))
    res["lines"] = _run_gcov(work, src.name)
    res["complete"] = res["exit_code"] == 0 and has_gcda
    return res


def collect_coverage(case_id: str) -> dict:
    """Coverage for one case; writes out/coverage/<case_id>.json; returns {line: count}."""
    case = json.loads((paths.CASES / f"{case_id}.json").read_text())
    orig = paths.ORIGINAL_SOURCE.read_text()
    new_src, subs = substitute_source(orig, case["inputs"])
    ol, nl = orig.split("\n"), new_src.split("\n")
    assert len(ol) == len(nl), "substitution changed line count"
    changed = {i + 1 for i, (a, b) in enumerate(zip(ol, nl)) if a != b}
    assert changed == {s["line"] for s in subs}, "substitution touched unexpected lines"
    work = paths.BUILD_CASES / case_id / "cov"
    work.mkdir(parents=True, exist_ok=True)
    src = paths.BUILD_CASES / case_id / SRC_NAME
    src.write_text(new_src)
    res = collect_coverage_for_source(src, work)
    total = len(ol) - (1 if ol[-1] == "" else 0)
    assert all(1 <= n <= total for n in res["lines"]), "coverage line outside source"
    out = {"case_id": case_id, "file": SRC_NAME, "complete": res["complete"],
           "exit_code": res["exit_code"], "total_source_lines": total,
           "lines": {str(n): c for n, c in sorted(res["lines"].items())}}
    if "error" in res:
        out["error"] = res["error"]
    paths.OUT_COVERAGE.mkdir(parents=True, exist_ok=True)
    (paths.OUT_COVERAGE / f"{case_id}.json").write_text(json.dumps(out, indent=2) + "\n")
    return res["lines"]


def collect_all() -> list:
    rows = []
    for p in sorted(paths.CASES.glob("*.json")):
        cid = p.stem
        lines = collect_coverage(cid)
        out = json.loads((paths.OUT_COVERAGE / f"{cid}.json").read_text())
        ex = sum(1 for c in lines.values() if c > 0)
        rows.append((cid, out["complete"], out["exit_code"], ex, len(lines)))
    return rows


if __name__ == "__main__":
    rows = [(a, collect_coverage(a) and None) for a in sys.argv[1:]] if sys.argv[1:] else collect_all()
    if not sys.argv[1:]:
        for cid, comp, ec, ex, tot in rows:
            print(f"{cid:40s} complete={comp!s:5s} exit={ec} executed={ex}/{tot}")
