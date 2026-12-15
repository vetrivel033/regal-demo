"""Run a case against the C# conversion (dotnet/Legacy.Runner).

The runner prints the same report the Fortran program prints; its stdout is parsed with the
same pipeline.parse_output used for the Fortran baseline, so both sides are compared on the
same print-rounded values. Writes out/csharp/<case_id>.json in the shape of out/fortran
(`compiler` names the .NET SDK and runtime; `substitutions` is always empty because the C#
reads its inputs from the case file).
"""
import json
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

from pipeline import paths
from pipeline.parse_output import parse_output

RUN_TIMEOUT_S = 60


def build_runner() -> None:
    """Build Legacy.Runner in Release (idempotent; fast when nothing changed)."""
    p = subprocess.run(["dotnet", "build", str(paths.RUNNER_PROJECT), "-c", "Release", "--nologo", "-v", "q"],
                       capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError("dotnet build failed:\n" + p.stdout + p.stderr)


@lru_cache(maxsize=1)
def compiler_string() -> str:
    sdk = subprocess.run(["dotnet", "--version"], capture_output=True, text=True).stdout.strip()
    runtime = subprocess.run(["dotnet", str(paths.RUNNER_DLL), "--version"],
                             capture_output=True, text=True).stdout.strip()
    return f".NET SDK {sdk}; runtime: {runtime}; configuration: Release"


def run_case_csharp(case_path, out_dir: Path = None, build: bool = True) -> dict:
    case_path = Path(case_path)
    case = json.loads(case_path.read_text())
    cid = case["id"]
    out_dir = Path(out_dir) if out_dir else paths.OUT_CSHARP
    if build:
        build_runner()
    result = {"case_id": cid, "inputs": case["inputs"], "outputs": {}, "exit_code": None,
              "stderr": "", "compiler": compiler_string(), "substitutions": [], "stdout": ""}
    try:
        p = subprocess.run(["dotnet", str(paths.RUNNER_DLL), str(case_path)],
                           capture_output=True, text=True, timeout=RUN_TIMEOUT_S)
        result["exit_code"] = p.returncode
        result["stdout"] = p.stdout
        result["stderr"] = p.stderr
    except subprocess.TimeoutExpired as e:
        result["exit_code"] = 124
        result["stdout"] = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        result["stderr"] = f"TIMEOUT after {RUN_TIMEOUT_S}s"
    result["outputs"] = parse_output(result["stdout"])
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{cid}.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result


def run_all(cases_dir: Path = None) -> list:
    build_runner()
    return [run_case_csharp(p, build=False) for p in sorted((cases_dir or paths.CASES).glob("*.json"))]


if __name__ == "__main__":
    targets = [Path(a) for a in sys.argv[1:]]
    if targets:
        build_runner()
        res = [run_case_csharp(t, build=False) for t in targets]
    else:
        res = run_all()
    for r in res:
        print(f"{r['case_id']:40s} exit={r['exit_code']} outputs={len(r['outputs'])}")
