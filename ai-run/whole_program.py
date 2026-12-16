"""Step 6: whole-program comparison of the AI conversion against the original Fortran program.

For every case in cases/ and ai-run/cases/:
  - build and run the original program (pipeline.run_fortran.run_case, gfortran -std=legacy -O0)
  - run the C# conversion (ai-run/dotnet Tca.Runner)
  - compare the printed report character for character, and every parsed value under
    pipeline/tolerances.json (the tolerances were written before this run)
  - collect line and branch coverage of the original with gcov -b
Writes ai-run/out/whole_program.json. Usage: python3 -m ai-run.whole_program  (run from repo root:
python3 ai-run/whole_program.py)
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pipeline.run_fortran import run_case, substitute_source  # noqa: E402
from pipeline.parse_output import parse_output  # noqa: E402
from pipeline.compare import compare_case  # noqa: E402
from pipeline import paths  # noqa: E402

AI = ROOT / "ai-run"
RUNNER = AI / "dotnet" / "Tca.Runner" / "bin" / "Release" / "net8.0" / "Tca.Runner.dll"
TOL = json.loads((ROOT / "pipeline" / "tolerances.json").read_text())
MAIN_LINES = range(23, 196)


def run_csharp(case_path: Path) -> dict:
    p = subprocess.run(["dotnet", str(RUNNER), str(case_path)], capture_output=True, text=True, timeout=120)
    return {"exit_code": p.returncode, "stdout": p.stdout, "stderr": p.stderr, "outputs": parse_output(p.stdout) if p.stdout else {}}


def branch_coverage(case: dict, work: Path) -> dict:
    """gcov -b on the case's generated source. Returns {line: [taken counts per branch]} and line counts."""
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    src, _ = substitute_source(paths.ORIGINAL_SOURCE.read_text(), case["inputs"])
    (work / "t.f").write_text(src)
    subprocess.run(["gfortran", "-std=legacy", "-O0", "--coverage", "t.f", "-o", "t"], cwd=work, check=True, capture_output=True)
    subprocess.run(["./t"], cwd=work, capture_output=True, timeout=60)
    subprocess.run(["gcov", "-b", "-c", "t.f"], cwd=work, capture_output=True)
    lines, branches, cur = {}, {}, None
    gc = work / "t.f.gcov"
    if not gc.exists():
        return {"lines": {}, "branches": {}}
    for row in gc.read_text().splitlines():
        m = re.match(r"\s*([^:]+):\s*(\d+):", row)
        if m:
            cnt, ln = m.group(1).strip(), int(m.group(2))
            cur = ln
            if cnt not in ("-",):
                lines[ln] = 0 if cnt.startswith("#") else int(cnt.rstrip("*"))
            continue
        b = re.match(r"branch\s+\d+\s+(taken (\d+)|never executed)", row)
        if b and cur is not None:
            branches.setdefault(cur, []).append(int(b.group(2)) if b.group(2) else 0)
    return {"lines": lines, "branches": branches}


def main():
    case_files = sorted((ROOT / "cases").glob("*.json")) + sorted((AI / "cases").glob("*.json"))
    out_f = AI / "out" / "fortran"
    records, line_hits, branch_hits = [], {}, {}
    for cp in case_files:
        case = json.loads(cp.read_text())
        f = run_case(cp, out_dir=out_f)
        c = run_csharp(cp)
        c["case_id"] = case["id"]
        rec = compare_case(f, c, TOL)
        text_same = f["exit_code"] == 0 and c["exit_code"] == 0 and f["stdout"] == c["stdout"]
        failed = [o for o in rec["outputs"] if not o["pass"]]
        records.append({
            "case_id": case["id"], "kind": case.get("kind"), "source": "ai-generated" if cp.parent.name == "cases" and cp.parent.parent == AI else "existing",
            "fortran_exit": f["exit_code"], "csharp_exit": c["exit_code"], "csharp_stderr": c["stderr"].strip()[:300],
            "report_text_identical": text_same, "values_compared": len(rec["outputs"]),
            "values_failed": len(failed), "failed_examples": failed[:5], "pass": rec["pass"],
        })
        cov = branch_coverage(case, AI / "build" / "cov" / case["id"])
        complete = f["exit_code"] == 0
        if complete:
            for ln, n in cov["lines"].items():
                line_hits[ln] = line_hits.get(ln, 0) + n
            for ln, bs in cov["branches"].items():
                acc = branch_hits.setdefault(ln, [0] * len(bs))
                for i, n in enumerate(bs):
                    if i < len(acc):
                        acc[i] += n
        print(f"{case['id']:40s} fortran={f['exit_code']:>4} csharp={c['exit_code']:>2} text_identical={text_same} values={len(rec['outputs'])} failed={len(failed)}")
    main_exec = [ln for ln in line_hits if ln in MAIN_LINES]
    unrun = sorted(ln for ln in main_exec if line_hits[ln] == 0)
    untaken = sorted({ln for ln, bs in branch_hits.items() if ln in MAIN_LINES and any(n == 0 for n in bs)})
    summary = {
        "cases": len(records),
        "report_text_identical": sum(r["report_text_identical"] for r in records),
        "values_compared": sum(r["values_compared"] for r in records),
        "values_failed": sum(r["values_failed"] for r in records),
        "main_program_coverage": {
            "executable_lines": len(main_exec), "lines_never_run": unrun,
            "branch_points": len([ln for ln in branch_hits if ln in MAIN_LINES]),
            "lines_with_an_untaken_branch": untaken,
            "note": "Only cases where the original exited normally count as evidence of what ran.",
        },
    }
    (AI / "out").mkdir(exist_ok=True)
    (AI / "out" / "whole_program.json").write_text(json.dumps({"summary": summary, "cases": records}, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
