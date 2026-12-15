"""Reference strings for gfortran F-editing (Fw.d), used by the C# report tests.

The Fortran program prints with F15.7, F7.2, F4.2 and F5.1. The C# runner must
print exactly what gfortran prints (rounding, ties, negative zero, dropped leading
zero, NaN/Infinity text, ***** overflow). This script prints a fixed set of values
(edge cases plus seeded random values) through gfortran and writes
dotnet/Legacy.Calc.Tests/Fixtures/gfortran_fedit.txt, one line per value:
  <hex bits>|<F15.7>|<F7.2>|<F4.2>|<F5.1>|
"""
import random
import struct
import subprocess

from pipeline import paths
from pipeline.run_fortran import FFLAGS

OUT = paths.ROOT / "dotnet" / "Legacy.Calc.Tests" / "Fixtures" / "gfortran_fedit.txt"
WORK = paths.ROOT / "build" / "fedit_reference"
PROGRAM = """      IMPLICIT REAL*8 (A-H,O-Z)
      INTEGER*8 IB
   10 READ (5,'(Z16)',END=99) IB
      V=TRANSFER(IB,V)
      WRITE (6,'(Z16.16,A1,F15.7,A1,F7.2,A1,F4.2,A1,F5.1,A1)') IB,'|',V,
     +  '|',V,'|',V,'|',V,'|'
      GOTO 10
   99 END
"""
EDGE = [0.0, -0.0, float("nan"), float("inf"), float("-inf"), 0.125, -0.125, 0.375, 2.5,
        0.05, 0.95, -0.5, -0.004, -0.04, -1e-8, -5e-8, 5e-8, 4.9e-8, -4.9e-8, 1.01, 9.995,
        99.95, 999.95, 9999.95, 99999.95, -9999.95, 1e7, 1e8, -1e7, 12345678.9, -1234567.89,
        123456789.0, struct.unpack("<d", bytes.fromhex("000000000000f8ff"))[0], 2.5e-8, 7.5e-8, -2.5e-8, 1.5e-7, -1.5e-7, 60.0, -60.0, 5.0, 100.0,
        -100.0, 1000.0, -999.99, 9999.99, -99.99, 1e300, -1e-300, 5e-324]


def values():
    rnd = random.Random(4)
    vals = list(EDGE)
    for _ in range(3000):
        v = rnd.choice([-1, 1]) * 10 ** rnd.uniform(-12, 9)
        k = rnd.randint(-10 ** 6, 10 ** 6)
        vals += [v, k / 8.0, k / 2 ** rnd.randint(1, 30), round(v, rnd.randint(0, 8))]
    return vals


def build():
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "fedit.f").write_text(PROGRAM)
    subprocess.run(["gfortran", *FFLAGS, "fedit.f", "-o", "fedit"], cwd=WORK, check=True)
    hexes = "".join("%016X\n" % struct.unpack("<Q", struct.pack("<d", v))[0] for v in values())
    out = subprocess.run(["./fedit"], cwd=WORK, input=hexes, capture_output=True, text=True,
                         check=True).stdout
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(out)
    return out


if __name__ == "__main__":
    print(f"{len(build().splitlines())} lines -> {OUT}")
