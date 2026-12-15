"""Build out/mapping.json: Fortran line ranges -> C# line ranges.

Each entry: {"fortran": {"file", "start", "end"}, "csharp": {"file", "start", "end", "member"}, "note"?}.
C# line numbers are not typed by hand: every entry names text anchors in the C# file and the
line numbers are looked up, so the mapping stays correct when the C# is edited (and the build
fails loudly when an anchor disappears). The script also checks that every executable Fortran
line (any line gcov reports in out/coverage) lies inside at least one mapped range.
"""
import json
import re
import sys

from pipeline import paths

FORTRAN = "source/original/tca_program1.f"
CALC = "dotnet/Legacy.Calc/"
RUNNER = "dotnet/Legacy.Runner/"
K = CALC + "KinematicErrorCalculator.cs"
G = CALC + "GearGeometry.cs"
I = CALC + "GearPairInputs.cs"
U = CALC + "ContactUnknowns.cs"
A = CALC + "Angles.cs"
M = CALC + "MisalignmentMatrix.cs"
E = CALC + "ContactEquations.cs"
N = CALC + "NewtonSolver.cs"
L = CALC + "LuDecomposition.cs"
T = CALC + "TableCapacityExceededException.cs"
R = RUNNER + "FortranReport.cs"
P = RUNNER + "Program.cs"

REAL4 = ("Precision: FLOAT() returns default REAL (REAL*4) even under IMPLICIT REAL*8; gfortran widens it "
         "to REAL*8 afterwards (checked with -fdump-tree-original). Reproduced with FortranArithmetic.Float, "
         "i.e. (double)(float)n. Exact for integers up to 2^24, so no numeric effect for these inputs.")

# (fortran start, fortran end, C# file, member, start anchor, end anchor, note)
# Anchors are substrings (or (after, text) pairs). The start anchor is searched from the member's
# declaration line, the end anchor from the start line.
SPEC = [
    # ---------------- MAIN (lines 23-195) ----------------
    (23, 23, K, "KinematicErrorCalculator.Calculate",
     "public KinematicErrorResult Calculate(", "public KinematicErrorResult Calculate(",
     "Main program entry. IMPLICIT REAL*8 (A-H,O-Z) -> every real variable is a C# double; the default-REAL "
     "(single precision) spots are reproduced explicitly where they occur (lines 88, 93, 96, 104, 131, 158)."),
    (24, 24, K, "KinematicErrorCalculator.LegacyTableCapacity",
     "public const int LegacyTableCapacity", "throw new TableCapacityExceededException(",
     "DIMENSION Z(99),ERR(99),ERROR(99): the C# arrays are sized from the inputs, and the original limit of "
     "99 is kept as an explicit check before any calculation."),
    (24, 24, T, "TableCapacityExceededException",
     "public sealed class TableCapacityExceededException", "public int Capacity",
     "The Fortran never checks the 99-element limit and overruns its arrays (invalid_step_tiny segfaults). "
     "The C# refuses such inputs with this exception; the runner exits with code 2."),
    (25, 26, U, "ContactUnknowns",
     "public static class ContactUnknowns", "public const int Count",
     "COMMON /BLOCA1/ is replaced: X(1..5) become a solver vector indexed by these named constants; "
     "Y, A, Y1, IPVT, WORK become locals of NewtonSolver and LuDecomposition; EPSI, DELTA, NC are "
     "NewtonSolver settings; X(7..9) become locals and result fields; X(10), X(11) become "
     "ContactEquations.PinionContactRadius/GearContactRadius."),
    (27, 28, G, "GearGeometry",
     "public sealed class GearGeometry", "public double CrowningConstant",
     "COMMON /BLOCA2/ is replaced: the fixed values become this immutable GearGeometry; S, SF, CF (which "
     "change during the run) become explicit state of ContactEquations; XP..YG are locals of FUNC; "
     "ALPHA, RL, SA, CA, SAK, CAK, A1 and CONST(2..9) are never used and are dropped."),
    (34, 37, K, "KinematicErrorCalculator.Calculate",
     "// Not converted: NDBUG", "assigned in the listing but never read",
     "IN, LP (unit numbers) and NDBUG (debug switch) have no calculation role. Output to unit LP=6 "
     "is Console.Out in Legacy.Runner; NDBUG is never read in the listing."),
    (45, 47, N, "NewtonSolver.NewtonSolver",
     "public NewtonSolver(int maxIterations = 100", "public NewtonSolver(int maxIterations = 100",
     "NC=100, DELTA=1.D-3, EPSI=1.D-12 become constructor defaults."),
    (49, 50, U, "ContactUnknowns.Count",
     "public const int Count", "public const int Count",
     "NE=5 is the size of the contact system. NDIM=10 (declared leading dimension of A) is not needed: "
     "C# arrays carry their own size."),
    (51, 51, A, "Angles.DegreesToRadians",
     "DegreesToRadians = Math.Atan(1.0) / 45.0", "DegreesToRadians = Math.Atan(1.0) / 45.0", None),
    (60, 78, I, "GearPairInputs.ListingDefaults",
     "public static GearPairInputs ListingDefaults", "PinionStepDeg: 1.0);",
     "Hard-coded input assignments become one immutable input record; the listing values are kept as "
     "ListingDefaults and each case file overrides them (Legacy.Runner/CaseFile.cs). RKSI and FEEI are "
     "stored in degrees and multiplied by DR where the Fortran does (GearGeometry, TableLayout). "
     "HDC (line 64) is never read and is not converted."),
    (88, 92, G, "GearGeometry.GearGeometry",
     "// Line 88: RP = FLOAT(N1)/2./PN", "SinPressureAngle = Math.Sin(PressureAngle);",
     "Precision: line 88 is RP=FLOAT(N1)/2./PN. FLOAT() and the literal '2.' are default REAL (REAL*4), so "
     "FLOAT(N1)/2. is a single-precision division, widened before /PN (gfortran tree: "
     "(real(kind=8)) ((real(kind=4)) n1 / 2.0e+0) / pn). C#: float halfTeeth = (float)n1 / 2f; then / pn. "
     "Exact for any even N1 below 2^24."),
    (93, 96, K, "KinematicErrorCalculator.TableLayout.For",
     "double feei = inputs.PinionStepDeg * dr;", "double fii = 360.0 / inputs.GearRatio / n1;",
     REAL4 + " NCOEF=... assigns REAL*8 to INTEGER: FortranArithmetic.ToInteger truncates toward zero and "
     "returns -2147483648 for NaN/out-of-range like gfortran's cvttsd2si (zero step or zero teeth give +Inf). "
     "N and NT use unchecked (wrapping) integer arithmetic as the Fortran does. 0.3D0 is a REAL*8 literal."),
    (98, 102, M, "MisalignmentMatrix.Create",
     "var s = new double[3, 3]", "var s = new double[3, 3]",
     "Nested DO 5 loops that build the identity become an array initialiser."),
    (103, 107, K, "KinematicErrorCalculator.Calculate",
     "for (int ll = 1; ll <= inputs.MisalignmentCount; ll++)", "double gammaArcmin = gamma / dr * 60.0;",
     "DO 15 LL=1,NG -> for loop. " + REAL4.replace("Precision:", "Precision (line 104):")),
    (108, 108, M, "MisalignmentMatrix.Create", "if (crossedAxes)", "if (crossedAxes)", None),
    (109, 111, R, "FortranReport.BlockHeader",
     "private static void BlockHeader", "Append(\" (M)\\n\");",
     "WRITE (LP,10) and FORMAT 10 -> report text. 1H1 is printed literally as '1' by gfortran; "
     "'/' ends a line; F4.2 and F5.1 via FortranFormat.F."),
    (112, 115, M, "MisalignmentMatrix.Create", "s[0, 0] = cg;", "s[2, 2] = cg;", None),
    (116, 116, M, "MisalignmentMatrix.Create", "else", "else", None),
    (117, 119, R, "FortranReport.BlockHeader",
     "private static void BlockHeader", "Append(\" (M)\\n\");",
     "WRITE (LP,20) and FORMAT 20: same method, header text chosen by CrossedAxes."),
    (120, 124, M, "MisalignmentMatrix.Create", "s[1, 1] = cg;", "return s;", None),
    (127, 127, K, "KinematicErrorCalculator.SimulateMisalignment",
     "// Pass L=1 (lines 127-145)", "double reference = SolveReferenceContact(geometry, equations, x);",
     "DO 25 L=1,2 is a two-pass loop whose first pass only solves one contact (zero pinion rotation) and "
     "then jumps to the end with GO TO 25. It becomes two explicit steps: SolveReferenceContact, then the "
     "table loop. The N<1 branch reproduces what the Fortran does when the table is empty."),
    (128, 129, K, "KinematicErrorCalculator.ResetUnknowns",
     "private static void ResetUnknowns", "private static void ResetUnknowns",
     "DO 35 I=1,4: X(I)=0 -> Array.Clear of the first four unknowns."),
    (130, 132, K, "KinematicErrorCalculator.SimulateMisalignment",
     "for (int i = 1; i <= layout.Positions; i++)", "double fee1 = layout.PinionAngle(i);",
     "DO 45 -> for loop. " + REAL4.replace("Precision:", "Precision (line 131):") +
     " Line 132 (X(7)=0 when L=1) is the pinionAngle: 0.0 argument in SolveReferenceContact."),
    (133, 137, K, "KinematicErrorCalculator.SolveContact",
     "x[ContactUnknowns.PinionParameter] =", "_solver.Solve(equations, x);",
     "SF/CF are passed to the contact equations with SetPinionRotation instead of through COMMON. "
     "CALL NONLIN -> NewtonSolver.Solve; its outcome is ignored, as in the Fortran."),
    (138, 140, K, "KinematicErrorCalculator.SolveReferenceContact",
     "private double SolveReferenceContact", "return x[ContactUnknowns.GearSurfaceParameter] + x[ContactUnknowns.GearRotation];",
     "IF (L.EQ.1) ... XIN=X(8) -> the reference solve returns XIN."),
    (141, 143, R, "FortranReport.MeshTable",
     "o.Append(\"\\n\\n\\n\\n\");", "K-ERROR(S)",
     "WRITE (LP,30) and FORMAT 30 (column headings)."),
    (144, 145, K, "KinematicErrorCalculator.SolveReferenceContact",
     "return x[ContactUnknowns.GearSurfaceParameter] + x[ContactUnknowns.GearRotation];",
     "return x[ContactUnknowns.GearSurfaceParameter] + x[ContactUnknowns.GearRotation];",
     "GO TO 25 (leave the first pass) -> return from SolveReferenceContact."),
    (146, 151, K, "KinematicErrorCalculator.SimulateMisalignment",
     "double fee2 = x[ContactUnknowns.GearSurfaceParameter]", "kinematicErrors[i] = keArcsec;",
     "X(7), X(8), X(9) (overwritten in COMMON) become named locals; Z and ERR become per-block arrays."),
    (152, 153, R, "FortranReport.MeshTable",
     "foreach (var row in block.MeshTable)", ".Append('\\n');",
     "WRITE (LP,40) (X(J),J=7,11) / FORMAT 40 (1X,5F15.7,...) -> one report line per MeshTableRow. The "
     "calculator records the row (rows.Add) instead of printing."),
    (154, 154, K, "KinematicErrorCalculator.SimulateMisalignment",
     "rows.Add(new MeshTableRow", "rows.Add(new MeshTableRow", "45 CONTINUE: end of the table loop."),
    (155, 156, R, "FortranReport.RangeSection",
     "FIND THE WORKING RANGE FOR ONE TOOTH", "FIND THE WORKING RANGE FOR ONE TOOTH", "WRITE (LP,50) / FORMAT 50."),
    (157, 162, K, "KinematicErrorCalculator.SearchWorkingRange",
     "for (int i = 1; i <= layout.RangeCandidates; i++)", "excess[i] = (angle - layout.GearToothAngleDeg) * 3600.0;",
     "DO 55 -> for loop. " + REAL4.replace("Precision:", "Precision (line 158):")),
    (163, 164, R, "FortranReport.RangeSection",
     "foreach (var row in block.RangeSearch)", ".Append(F(row.GearRotationDeg, 15, 7))",
     "WRITE (LP,60) / FORMAT 60. Output stops at the second F15.7 because only three values are written."),
    (165, 165, K, "KinematicErrorCalculator.SearchWorkingRange",
     "rows.Add(new RangeSearchRow", "rows.Add(new RangeSearchRow", "55 CONTINUE."),
    (166, 172, K, "KinematicErrorCalculator.FindSignChange",
     "private static int? FindSignChange", "return null;",
     "DO 65 with 'GOTO 75' out of the loop -> a search function that returns the index (or null). "
     "ATEMP1/ATEMP2 become previous/current."),
    (173, 174, R, "FortranReport.RangeSection",
     "else", "MESHING IS DISCONTINOUS",
     "WRITE (LP,70) / FORMAT 70: printed when WorkingRange is null."),
    (175, 175, K, "KinematicErrorCalculator.SearchWorkingRange",
     "if (found is not int first)", "return (rows, null);",
     "GOTO 25 (skip the range evaluation) -> early return with no working range."),
    (176, 176, K, "KinematicErrorCalculator.FindSignChange",
     "return Math.Abs(previous) < Math.Abs(current) ? i - 1 : i;",
     "return Math.Abs(previous) < Math.Abs(current) ? i - 1 : i;",
     "Label 75 (target of GOTO 75): pick the start nearer to the crossing."),
    (177, 186, K, "KinematicErrorCalculator.SearchWorkingRange",
     "double emax = 0.0, emin = 0.0;", "return (rows, new WorkingRange(",
     "DO 85 -> for loop; ET=EMAX-EMIN and Z(I), Z(KK) go into the WorkingRange record."),
    (187, 189, R, "FortranReport.RangeSection",
     "if (block.WorkingRange is { } range)", "THE MAXIMUM KINEMATIC ERROR",
     "WRITE (LP,80) / FORMAT 80."),
    (190, 191, K, "KinematicErrorCalculator.Calculate",
     "blocks.Add(SimulateMisalignment(", "return new KinematicErrorResult(",
     "25 CONTINUE / 15 CONTINUE: loop ends; the blocks are returned as data."),
    (192, 193, R, "FortranReport.Render",
     "o.Append(\"1\\n\");", "o.Append(\"1\\n\");", "WRITE (LP,90) / FORMAT 90 (1H1)."),
    (194, 195, P, "Program",
     "Console.Out.Write(FortranReport.Render(result));", "return 0;",
     "STOP / END -> exit code 0 after the report is written."),

    # ---------------- FUNC (lines 197-250) ----------------
    (197, 206, E, "ContactEquations",
     "public sealed class ContactEquations", "public void Evaluate(double[] unknowns, double[] residuals)",
     "SUBROUTINE FUNC with COMMON inputs -> a class implementing INonlinearSystem: geometry via the "
     "constructor, S via SetMisalignment, SF/CF via SetPinionRotation, X(1..5) and Y(1..5) as arguments."),
    (209, 210, E, "ContactEquations.Evaluate",
     "double ef = -_g.CrowningConstant", "double def = -_g.CrowningConstant", None),
    (211, 225, E, "ContactEquations.Evaluate",
     "double ct = Math.Cos(theta);", "double t3 = feep / rmpg + ef + rksi - gf;",
     "Same operations in the same order (left-to-right), so results are bit-identical; checked by "
     "ContactEquationsTests against the original subroutine."),
    (226, 233, E, "ContactEquations.Evaluate",
     "double x11 =", "double nzp = cfpg * st;", "RNXP.. renamed nxp.."),
    (234, 239, E, "ContactEquations.Evaluate",
     "double xg = rg * sfee", "const double nzg = 0.0;", None),
    (240, 244, E, "ContactEquations.Evaluate",
     "residuals[0] =", "residuals[4] =", "S(I,J) (column-major, 1-based) -> s[i-1, j-1]."),
    (245, 246, E, "ContactEquations.Evaluate",
     "PinionContactRadius = Math.Sqrt", "GearContactRadius = Math.Sqrt",
     "X(10), X(11) written on every call -> properties updated on every Evaluate."),
    (247, 248, E, "ContactEquations.Evaluate",
     "PinionContactRadius = Math.Sqrt", "GearContactRadius = Math.Sqrt",
     "Commented-out debug WRITE in the listing; nothing to convert."),
    (249, 250, E, "ContactEquations.Evaluate",
     "GearContactRadius = Math.Sqrt", "GearContactRadius = Math.Sqrt", "RETURN / END."),

    # ---------------- NONLIN (lines 252-288) ----------------
    (252, 258, N, "NewtonSolver.Solve",
     "public NewtonOutcome Solve(", "var jacobian = new double[n, n];",
     "SUBROUTINE NONLIN with COMMON /BLOCA1/ -> Solve(system, unknowns) with local work arrays. The "
     "solver is generic (INonlinearSystem) instead of calling FUNC by name."),
    (260, 261, N, "NewtonSolver.Solve",
     "for (int iteration = 1; iteration <= _maxIterations; iteration++)", "system.Evaluate(unknowns, residuals);",
     "DO 5 I=1,NC -> for loop."),
    (264, 267, N, "NewtonSolver.Solve",
     "if (residuals.All(", "return new NewtonOutcome(Converged: true",
     "DO 15 with 'GO TO 25' (not converged) and 'GO TO 105' (converged) -> one All() test and a return. "
     "Written as !(|y| > EPSI) so a NaN residual counts as converged, exactly as .GT. does in the Fortran."),
    (268, 269, N, "NewtonSolver.Solve",
     "for (int k = 0; k < n; k++)", "jacobian[k, j] = (residuals[k] - perturbed[k]) / step;",
     "DO 35 Y1(J)=Y(J): no copy needed; the base residuals stay in their own array and perturbed "
     "evaluations go to a second array."),
    (270, 279, N, "NewtonSolver.Solve",
     "for (int j = 0; j < n; j++)", "jacobian[k, j] = (residuals[k] - perturbed[k]) / step;",
     "Backward finite-difference Jacobian, step |x|*DELTA (DELTA when x is exactly 0)."),
    (280, 283, N, "NewtonSolver.Solve",
     "var correction = LuDecomposition.Decompose(jacobian)", "var correction = LuDecomposition.Decompose(jacobian)",
     "DO 65 Y=-Y1, CALL DECOMP, CALL SOLVE -> Decompose(jacobian).Solve(-residuals). COND is computed and "
     "ignored, as in the Fortran."),
    (284, 286, N, "NewtonSolver.Solve",
     ("var correction", "for (int j = 0; j < n; j++)"), "unknowns[j] = unknowns[j] + correction[j];", None),
    (287, 288, N, "NewtonSolver.Solve",
     "return new NewtonOutcome(Converged: false", "return new NewtonOutcome(Converged: false",
     "Label 105 RETURN. Running out of iterations returns silently in the Fortran; the C# also returns "
     "normally but reports Converged=false (the calculator ignores it, as the Fortran does)."),

    # ---------------- DECOMP (lines 292-431) ----------------
    (292, 295, L, "LuDecomposition.Decompose",
     "public static LuDecomposition Decompose(", "var pivots = new int[",
     "In-place DECOMP(NDIM,N,A,COND,IPVT,WORK) -> Decompose(matrix) on a copy, returning factors, pivots "
     "(0-based), permutation sign (IPVT(N)) and COND."),
    (335, 337, L, "LuDecomposition.Decompose",
     "int sign = 1;", "return new LuDecomposition(a, pivots, sign, a[0, 0] != 0.0",
     "IPVT(N)=1; IF (N.EQ.1) GO TO 150 -> an early return for the 1-by-1 case (lines 425-430)."),
    (339, 345, L, "LuDecomposition.Decompose",
     "double anorm = 0.0;", "anorm = colSum;", None),
    (348, 375, L, "LuDecomposition.Decompose",
     "for (int k = 0; k < n - 1; k++)", "a[i, j] = a[i, j] + a[i, k] * t;",
     "'GO TO 70' (zero pivot) and 'GO TO 60' (zero entry) jump to the loop ends -> continue."),
    (385, 394, L, "LuDecomposition.EstimateCondition",
     "for (int k = 0; k < n; k++)", "work[k] = -(ek + t) / a[k, k];",
     "'GO TO 90' skips an empty inner loop when K=1 -> the C# loop simply has no iterations. "
     "'GO TO 160' (exact singularity) -> return 1.0E32."),
    (395, 407, L, "LuDecomposition.EstimateCondition",
     "for (int k = n - 2; k >= 0; k--)", "(work[m], work[k]) = (work[k], work[m]);",
     "LEGACY DEFECT kept: line 400 reads WORK(K), a constant in I, where the analogous loop at line 390 uses WORK(I); it appears to be a misprint. It only changes "
     "COND, which NONLIN never uses, so outputs are unaffected. 'GO TO 120' (no swap) -> if."),
    (409, 418, L, "LuDecomposition.EstimateCondition",
     "double ynorm = 0.0;", "znorm = znorm + Math.Abs(work[i]);", "CALL SOLVE on WORK -> SolveInPlace."),
    (421, 423, L, "LuDecomposition.EstimateCondition",
     "double condition = anorm * znorm / ynorm;", "return condition < 1.0 ? 1.0 : condition;", None),
    (425, 426, L, "LuDecomposition.Decompose",
     "if (n == 1)", "return new LuDecomposition(a, pivots, sign, a[0, 0] != 0.0",
     "Label 150 (1-by-1 case) reached by GO TO from line 336."),
    (429, 431, L, "LuDecomposition.EstimateCondition",
     "return ExactlySingular;", "return ExactlySingular;",
     "Label 160: COND=1.0D32 (exact singularity) -> ExactlySingular constant."),

    # ---------------- SOLVE (lines 432-478) ----------------
    (432, 435, L, "LuDecomposition.Solve",
     "public double[] Solve(double[] rightHandSide)", "private static void SolveInPlace(",
     "SOLVE(NDIM,N,A,B,IPVT) overwrites B -> Solve returns a new vector; the shared in-place routine is "
     "also used by the condition estimate."),
    (456, 457, L, "LuDecomposition.SolveInPlace",
     "int n = b.Length;", "int n = b.Length;",
     "'IF (N.EQ.1) GO TO 50' -> unnecessary: both loops have no iterations when n = 1."),
    (458, 466, L, "LuDecomposition.SolveInPlace",
     "// Forward elimination.", "b[i] = b[i] + a[i, k] * t;", None),
    (468, 475, L, "LuDecomposition.SolveInPlace",
     "// Back substitution.", "b[i] = b[i] + a[i, k] * t;", None),
    (476, 478, L, "LuDecomposition.SolveInPlace",
     "b[0] = b[0] / a[0, 0];", "b[0] = b[0] / a[0, 0];", "Label 50 / RETURN / END."),
]


def _member_line(lines, member):
    """Line index of the member's declaration (0 when not found, e.g. top-level statements)."""
    short = re.escape(member.split(".")[-1])
    decl = re.compile(rf"^\s*(public|private|internal|protected)\b[^=;]*\b{short}\b")
    for i, text in enumerate(lines):
        if decl.search(text):
            return i
    return 0


def _find(lines, anchor, start, label):
    """Index of the first line at or after `start` containing `anchor`.
    `anchor` may be (after, text): find `after` first, then `text` from there."""
    if isinstance(anchor, tuple):
        start = _find(lines, anchor[0], start, label)
        anchor = anchor[1]
    for i in range(start, len(lines)):
        if anchor in lines[i]:
            return i
    raise ValueError(f"anchor not found ({label}): {anchor!r}")


def build_mapping() -> list:
    entries = []
    for fs, fe, cs_file, member, a_start, a_end, note in SPEC:
        lines = (paths.ROOT / cs_file).read_text().split("\n")
        base = _member_line(lines, member)
        s = _find(lines, a_start, base, f"{fs}-{fe} start")
        e = _find(lines, a_end, s, f"{fs}-{fe} end")
        entry = {"fortran": {"file": FORTRAN, "start": fs, "end": fe},
                 "csharp": {"file": cs_file, "start": s + 1, "end": e + 1, "member": member}}
        if note:
            entry["note"] = note
        entries.append(entry)
    return entries


def executable_lines() -> set:
    lines = set()
    for f in paths.OUT_COVERAGE.glob("*.json"):
        lines |= {int(k) for k in json.loads(f.read_text())["lines"]}
    return lines


def uncovered(entries) -> list:
    mapped = set()
    for e in entries:
        mapped |= set(range(e["fortran"]["start"], e["fortran"]["end"] + 1))
    return sorted(executable_lines() - mapped)


def main() -> int:
    entries = build_mapping()
    missing = uncovered(entries)
    if missing:
        print(f"unmapped executable Fortran lines: {missing}", file=sys.stderr)
        return 1
    paths.OUT_MAPPING.write_text(json.dumps(entries, indent=2) + "\n")
    print(f"{len(entries)} entries -> {paths.OUT_MAPPING}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
