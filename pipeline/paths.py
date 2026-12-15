"""Single source of truth for repository paths."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIGINAL_SOURCE = ROOT / "source" / "original" / "tca_program1.f"
CASES = ROOT / "cases"
BUILD_CASES = ROOT / "build" / "cases"
OUT_FORTRAN = ROOT / "out" / "fortran"
OUT_COVERAGE = ROOT / "out" / "coverage"
OUT_FLOW = ROOT / "out" / "flow.json"
OUT_CSHARP = ROOT / "out" / "csharp"
OUT_MAPPING = ROOT / "out" / "mapping.json"
DOTNET = ROOT / "dotnet"
RUNNER_PROJECT = DOTNET / "Legacy.Runner" / "Legacy.Runner.csproj"
RUNNER_DLL = DOTNET / "Legacy.Runner" / "bin" / "Release" / "net8.0" / "Legacy.Runner.dll"
