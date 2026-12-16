"""Line and branch coverage of the original Fortran routines (FUNC, NONLIN, DECOMP, SOLVE) while the
routine-level oracle checks run against them. Builds oracle/routines.f with --coverage as a shared
library, points the tests at it (TCA_ORACLE_LIB), runs gcov -b, writes out/routine_coverage.json.
Line numbers are reported in the original listing's numbering (routines.f line 1 = listing line 196).
Run from the repo root: python3 ai-run/routine_coverage.py
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

AI = Path(__file__).resolve().parent
OFFSET = 195
work = AI / "build" / "routine_cov"
shutil.rmtree(work, ignore_errors=True)
work.mkdir(parents=True)
shutil.copy(AI / "oracle" / "routines.f", work / "routines.f")
subprocess.run(["gfortran", "-std=legacy", "-O0", "-fPIC", "-shared", "--coverage", "routines.f", "-o", "libtca_cov.so"], cwd=work, check=True)
env = {**__import__("os").environ, "TCA_ORACLE_LIB": str(work / "libtca_cov.so")}
t = subprocess.run(["dotnet", "test", str(AI / "dotnet" / "Tca.Oracle.Tests"), "--filter", "FullyQualifiedName~RoutineOracleTests"], env=env, capture_output=True, text=True)
assert t.returncode == 0, t.stdout[-2000:]
for g in work.glob("libtca_cov.so-routines.*"):
    shutil.copy(g, work / g.name.replace("libtca_cov.so-", ""))
subprocess.run(["gcov", "-b", "-c", "routines.f"], cwd=work, capture_output=True, check=True)
lines, branches, cur = {}, [], None
for row in (work / "routines.f.gcov").read_text().splitlines():
    m = re.match(r"\s*([^:]+):\s*(\d+):(.*)", row)
    if m:
        cnt, ln = m.group(1).strip(), int(m.group(2))
        cur = (ln + OFFSET, m.group(3).strip())
        if cnt != "-":
            lines[ln + OFFSET] = 0 if cnt.startswith("#") else int(cnt.rstrip("*"))
        continue
    b = re.match(r"branch\s+\d+\s+(?:taken (\d+)|never executed)", row)
    if b and cur:
        branches.append({"line": cur[0], "source": cur[1], "taken": int(b.group(1) or 0)})
out = {
    "executable_lines": len(lines), "lines_run": sum(1 for v in lines.values() if v > 0),
    "branch_outcomes": len(branches), "branch_outcomes_taken": sum(1 for b in branches if b["taken"] > 0),
    "untaken": [b for b in branches if b["taken"] == 0],
    "compiler": subprocess.run(["gfortran", "--version"], capture_output=True, text=True).stdout.splitlines()[0],
}
(AI / "out" / "routine_coverage.json").write_text(json.dumps(out, indent=2) + "\n")
print(json.dumps(out, indent=2))
