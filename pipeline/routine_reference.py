"""Routine-level reference values from the ORIGINAL Fortran subroutines.

The main program only prints 7-decimal results. To test each converted routine
(FUNC, NONLIN, DECOMP, SOLVE) at full REAL*8 precision we link the unchanged
subroutines (copied verbatim from source/original/tca_program1.f, line 196 to the
end) with a small driver program, call each routine on fixed inputs and print
every result as a 16-digit hex bit pattern (Z16). The C# unit tests compare
bit for bit.

Output: out/routine_reference.json
  {"compiler": ..., "cases": {<case_id>: {<name>: "<hex>"}}}
"""
import json
import subprocess
import sys
from pathlib import Path

from pipeline import paths
from pipeline.run_fortran import FFLAGS, _f, compiler_string

OUT = paths.ROOT / "out" / "routine_reference.json"
WORK = paths.ROOT / "build" / "routine_reference"
SUBROUTINES_FIRST_LINE = 196  # the 'C' line before SUBROUTINE FUNC
REFERENCE_CASES = ("anchor_intersecting_5min", "anchor_crossed_5min")
PINION_ANGLE_DEG = 5.0   # pinion rotation for the FUNC / NONLIN checks
MISALIGNMENT_ARCMIN = 5.0
# Fixed, non-converged unknowns for the FUNC check: X(1..5)
FUNC_POINT = (1.0e-3, 5.0e-2, 2.0e-2, 3.0e-4, 4.0e-4)
# Fixed 5x5 matrix (row-major as written) and right-hand side for DECOMP/SOLVE.
# Chosen so partial pivoting swaps rows and one eliminated entry is exactly zero.
LU_MATRIX = (
    (0.5, -2.0, 1.0, 0.0, 3.0),
    (-1.0, 0.5, 2.0, -3.0, 0.25),
    (2.0, 1.0, -7.0, 1.0, 1.0),
    (0.5, -3.0, 1.0, 5.0, -2.0),
    (3.0, 0.25, 1.0, -2.0, 8.0),
)
LU_RHS = (1.0, -2.0, 3.0, -4.0, 5.0)


def _driver(inputs: dict) -> str:
    common = """      IMPLICIT REAL*8 (A-H,O-Z)
      COMMON /BLOCA1/ X(11),Y(10),A(10,10),Y1(10),IPVT(10),WORK(10),
     +                EPSI,DELTA,NC,NE,NDIM
      COMMON /BLOCA2/ ALPHA,RKSI,RP,RG,RMPG,RL,SA,CA,DR,CK,SK,HDC,C,
     +                S(3,3),SF,CF,SAK,CAK,A1,XP,YP,ZP,XG,YG,R,CONST(9)
      DIMENSION AM(10,10),B(10),IP(10),WK(10)
"""
    fp = FUNC_POINT
    lines = [common,
             "      NC=100", "      DELTA=1.D-3", "      EPSI=1.D-12", "      NDIM=10", "      NE=5",
             "      DR=DATAN(1.D0)/45.D0",
             f"      PN={_f(inputs['pn'])}", f"      N1={int(inputs['n1'])}",
             f"      RMPG={_f(inputs['rmpg'])}", f"      RKSI={_f(inputs['pressure_angle_deg'])}*DR",
             f"      COE={_f(inputs['coe'])}", f"      R={_f(inputs['r'])}",
             f"      CONST(1)={_f(inputs['const1'])}", f"      NMIS={int(inputs['nmis'])}",
             # same expressions as the main program (lines 88-92, 98-124)
             "      RP=FLOAT(N1)/2./PN", "      RG=RP*RMPG", "      C=(RP+RG)*COE",
             "      CK=DCOS(RKSI)", "      SK=DSIN(RKSI)",
             "      DO 5 I=1,3", "      DO 5 J=1,3", "      S(I,J)=0.D0",
             "      IF (I.EQ.J) S(I,J)=1.D0", "    5 CONTINUE",
             f"      GAMMA={_f(MISALIGNMENT_ARCMIN)}/60.D0*DR",
             "      CG=DCOS(GAMMA)", "      SG=DSIN(GAMMA)",
             "      IF (NMIS.EQ.1) THEN",
             "      S(1,1)=CG", "      S(1,3)=-SG", "      S(3,1)=SG", "      S(3,3)=CG",
             "      ELSE",
             "      S(2,2)=CG", "      S(2,3)=-SG", "      S(3,2)=SG", "      S(3,3)=CG",
             "      END IF",
             f"      X(7)={_f(PINION_ANGLE_DEG)}*DR",
             "      SF=DSIN(X(7))", "      CF=DCOS(X(7))",
             # FUNC at a fixed point
             f"      X(1)={_f(fp[0])}", f"      X(2)={_f(fp[1])}", f"      X(3)={_f(fp[2])}",
             f"      X(4)={_f(fp[3])}", f"      X(5)={_f(fp[4])}",
             "      CALL FUNC",
             "      DO 10 I=1,5",
             "   10 WRITE (6,100) 'func.y', I, Y(I)",
             "      WRITE (6,100) 'func.x', 10, X(10)",
             "      WRITE (6,100) 'func.x', 11, X(11)",
             # NONLIN from the main program's starting point (lines 128-137)
             "      DO 20 I=1,4", "   20 X(I)=0.D0",
             "      X(5)=DASIN(RP*X(7)*SK/R)", "      X(2)=X(7)/RMPG",
             "      CALL NONLIN",
             "      DO 30 I=1,5",
             "   30 WRITE (6,100) 'nonlin.x', I, X(I)",
             "      WRITE (6,100) 'nonlin.x', 10, X(10)",
             "      WRITE (6,100) 'nonlin.x', 11, X(11)",
             # DECOMP / SOLVE on a fixed matrix
             ]
    for i, row in enumerate(LU_MATRIX, 1):
        for j, v in enumerate(row, 1):
            lines.append(f"      AM({i},{j})={_f(v)}")
    for i, v in enumerate(LU_RHS, 1):
        lines.append(f"      B({i})={_f(v)}")
    lines += [
        "      CALL DECOMP (10,5,AM,COND,IP,WK)",
        "      WRITE (6,100) 'decomp.cond', 0, COND",
        "      DO 40 J=1,5", "      DO 40 I=1,5",
        "   40 WRITE (6,100) 'decomp.a', 10*I+J, AM(I,J)",
        "      DO 45 I=1,5", "   45 WRITE (6,110) 'decomp.ipvt', I, IP(I)",
        "      CALL SOLVE (10,5,AM,B,IP)",
        "      DO 50 I=1,5", "   50 WRITE (6,100) 'solve.b', I, B(I)",
        "  100 FORMAT (A,1X,I3,1X,Z16.16)",
        "  110 FORMAT (A,1X,I3,1X,I16)",
        "      END",
    ]
    return "\n".join(lines) + "\n"


def build_reference() -> dict:
    src_lines = paths.ORIGINAL_SOURCE.read_text().split("\n")
    subroutines = "\n".join(src_lines[SUBROUTINES_FIRST_LINE - 1:])
    WORK.mkdir(parents=True, exist_ok=True)
    result = {"compiler": compiler_string(), "pinion_angle_deg": PINION_ANGLE_DEG,
              "misalignment_arcmin": MISALIGNMENT_ARCMIN, "func_point": list(FUNC_POINT),
              "lu_matrix": [list(r) for r in LU_MATRIX], "lu_rhs": list(LU_RHS), "cases": {}}
    for cid in REFERENCE_CASES:
        inputs = json.loads((paths.CASES / f"{cid}.json").read_text())["inputs"]
        src = WORK / f"{cid}.f"
        src.write_text(_driver(inputs) + subroutines)
        exe = WORK / cid
        subprocess.run(["gfortran", *FFLAGS, str(src), "-o", str(exe)], check=True,
                       capture_output=True, text=True)
        out = subprocess.run([str(exe)], check=True, capture_output=True, text=True).stdout
        values = {}
        for line in out.splitlines():
            name, idx, val = line.split()
            values[f"{name}[{int(idx)}]"] = val if not name.endswith("ipvt") else int(val)
        result["cases"][cid] = {"inputs": inputs, "values": values}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result


if __name__ == "__main__":
    r = build_reference()
    for cid, c in r["cases"].items():
        print(f"{cid}: {len(c['values'])} values", file=sys.stdout)
