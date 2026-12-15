"""Single source of truth for repository paths."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIGINAL_SOURCE = ROOT / "source" / "original" / "tca_program1.f"
CASES = ROOT / "cases"
BUILD_CASES = ROOT / "build" / "cases"
OUT_FORTRAN = ROOT / "out" / "fortran"
