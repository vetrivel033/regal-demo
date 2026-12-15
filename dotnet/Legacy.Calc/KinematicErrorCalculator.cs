using static Legacy.Calc.FortranArithmetic;

namespace Legacy.Calc;

/// <summary>
/// The main program of Program I (lines 23-195): simulates the meshing of the crowned pinion with the
/// involute gear for each misalignment angle, tabulates the transmission (kinematic) error and finds the
/// working range of one tooth and the peak-to-peak kinematic error over it.
/// </summary>
/// <remarks>
/// Calculation only: the result is returned as data and printed elsewhere (Legacy.Runner).
/// The Fortran's GO TO structure maps as follows:
/// "GO TO 25" after the reference contact becomes a return from <see cref="SolveReferenceContact"/>;
/// the "GOTO 75" search for a sign change becomes <see cref="FindSignChange"/>;
/// "MESHING IS DISCONTINOUS" (GOTO 25 without a range) becomes a null <see cref="WorkingRange"/>.
/// </remarks>
public sealed class KinematicErrorCalculator
{
    /// <summary>Size of the result arrays Z, ERR and ERROR in the original program (line 24).</summary>
    public const int LegacyTableCapacity = 99;

    private readonly NewtonSolver _solver;

    public KinematicErrorCalculator(NewtonSolver? solver = null) => _solver = solver ?? new NewtonSolver();

    public KinematicErrorResult Calculate(GearPairInputs inputs)
    {
        // Not converted: NDBUG (line 37, debug-print switch) and HDC (line 64, dedendum height) are
        // assigned in the listing but never read; IN (line 34) names an input unit that is never used.
        double dr = Angles.DegreesToRadians;
        var geometry = new GearGeometry(inputs);
        var layout = TableLayout.For(inputs, dr);

        if (layout.Positions > LegacyTableCapacity || layout.RangeCandidates > LegacyTableCapacity)
            throw new TableCapacityExceededException(Math.Max(layout.Positions, layout.RangeCandidates), LegacyTableCapacity);

        var blocks = new List<MisalignmentResult>();
        for (int ll = 1; ll <= inputs.MisalignmentCount; ll++)
        {
            // Line 104: GAMMA = GAMMAI*FLOAT(LL-1)/60.D0*DR (FLOAT is single precision).
            double gamma = inputs.MisalignmentStepArcmin * Float(ll - 1) / 60.0 * dr;
            var equations = new ContactEquations(geometry);
            equations.SetMisalignment(MisalignmentMatrix.Create(inputs.CrossedAxes, gamma));
            double gammaArcmin = gamma / dr * 60.0; // line 107: printed in the block header
            blocks.Add(SimulateMisalignment(geometry, layout, equations, inputs.CrossedAxes, gammaArcmin));
        }
        return new KinematicErrorResult(inputs.CenterDistanceCoefficient, blocks);
    }

    /// <summary>Table dimensions derived from the pinion step (lines 93-96).</summary>
    private readonly record struct TableLayout(double PinionStep, int PositionsPerTooth, int Positions, int RangeCandidates, double GearToothAngleDeg)
    {
        public static TableLayout For(GearPairInputs inputs, double dr)
        {
            double feei = inputs.PinionStepDeg * dr;                                  // FEEI (radians)
            double n1 = Float(inputs.PinionTeeth);
            int ncoef = ToInteger(360.0 * dr / feei / n1 + 0.3);                      // NCOEF: steps per pinion tooth
            int n = unchecked(ncoef * 2 + 1);                                          // N: table rows (two teeth)
            int nt = unchecked(n - ncoef);                                             // NT: candidate ranges
            double fii = 360.0 / inputs.GearRatio / n1;                               // FII: one gear tooth (deg)
            return new TableLayout(feei, ncoef, n, nt, fii);
        }

        /// <summary>Line 131: pinion angle (radians) of table position i (1-based), centred on zero.</summary>
        public double PinionAngle(int i) => PinionStep * Float(i - (Positions + 1) / 2);
    }

    /// <summary>One misalignment angle: the body of the Fortran DO 15 loop (lines 104-190).</summary>
    private MisalignmentResult SimulateMisalignment(GearGeometry geometry, TableLayout layout,
        ContactEquations equations, bool crossedAxes, double gammaArcmin)
    {
        var x = new double[ContactUnknowns.Count];

        // Pass L=1 (lines 127-145): solve the contact at zero pinion rotation; its gear rotation is the
        // reference subtracted from every later gear angle. The Fortran does this inside the first
        // iteration of the table loop, so with an empty table (N < 1) it never happens and the
        // first pass falls through to a range search over an empty table.
        if (layout.Positions < 1)
        {
            var empty = SearchWorkingRange(layout, Array.Empty<double>(), Array.Empty<double>());
            return new MisalignmentResult(gammaArcmin, crossedAxes, Array.Empty<MeshTableRow>(),
                empty.Rows, empty.Range, ReferencePassSkipped: true);
        }
        double reference = SolveReferenceContact(geometry, equations, x);

        // Pass L=2 (lines 128-154): the contact table.
        ResetUnknowns(x);
        var rows = new List<MeshTableRow>(layout.Positions);
        var gearAngles = new double[layout.Positions + 1];       // Z(I), 1-based
        var kinematicErrors = new double[layout.Positions + 1];  // ERR(I), 1-based
        for (int i = 1; i <= layout.Positions; i++)
        {
            double fee1 = layout.PinionAngle(i);
            SolveContact(geometry, equations, x, fee1);
            double fee2 = x[ContactUnknowns.GearSurfaceParameter] + x[ContactUnknowns.GearRotation] - reference;
            double fee1Deg = fee1 / Angles.DegreesToRadians;
            double fee2Deg = fee2 / Angles.DegreesToRadians;
            double keArcsec = (fee2Deg - fee1Deg / geometry.GearRatio) * 3600.0;
            gearAngles[i] = fee2Deg;
            kinematicErrors[i] = keArcsec;
            rows.Add(new MeshTableRow(fee1Deg, fee2Deg, keArcsec, equations.PinionContactRadius, equations.GearContactRadius));
        }

        var search = SearchWorkingRange(layout, gearAngles, kinematicErrors);
        return new MisalignmentResult(gammaArcmin, crossedAxes, rows, search.Rows, search.Range);
    }

    /// <summary>Lines 131-140 with L=1: contact at zero pinion rotation; returns XIN = X(2) + X(3).</summary>
    private double SolveReferenceContact(GearGeometry geometry, ContactEquations equations, double[] x)
    {
        ResetUnknowns(x);
        SolveContact(geometry, equations, x, pinionAngle: 0.0);
        return x[ContactUnknowns.GearSurfaceParameter] + x[ContactUnknowns.GearRotation];
    }

    /// <summary>DO 35 (lines 128-129): X(1)..X(4) = 0 at the start of each pass; X(5) is set per position.</summary>
    private static void ResetUnknowns(double[] x) => Array.Clear(x, 0, ContactUnknowns.PinionParameter);

    /// <summary>
    /// Lines 133-137: starting values for the pinion parameter and the gear surface parameter, then
    /// NONLIN. The other unknowns keep their values from the previous position, as in the Fortran.
    /// </summary>
    private void SolveContact(GearGeometry geometry, ContactEquations equations, double[] x, double pinionAngle)
    {
        x[ContactUnknowns.PinionParameter] =
            Math.Asin(geometry.PinionPitchRadius * pinionAngle * geometry.SinPressureAngle / geometry.GeneratingRadius);
        x[ContactUnknowns.GearSurfaceParameter] = pinionAngle / geometry.GearRatio;
        equations.SetPinionRotation(pinionAngle);
        _solver.Solve(equations, x); // the legacy program does not check convergence
    }

    /// <summary>
    /// Lines 155-189: for each start position, the gear rotation over one pinion tooth (NCOEF steps);
    /// the working range starts where that rotation crosses one gear tooth angle FII from above, and the
    /// maximum kinematic error is the peak-to-peak error over the range.
    /// </summary>
    private static (IReadOnlyList<RangeSearchRow> Rows, WorkingRange? Range) SearchWorkingRange(
        TableLayout layout, double[] gearAngles, double[] kinematicErrors)
    {
        int ncoef = layout.PositionsPerTooth;
        var rows = new List<RangeSearchRow>();
        var excess = new double[Math.Max(layout.RangeCandidates, 0) + 1]; // ERROR(I), 1-based
        for (int i = 1; i <= layout.RangeCandidates; i++)
        {
            // Line 158: X(7) = FEEI*FLOAT(I-(N+1)/2)/DR/2.D0
            double start = layout.PinionAngle(i) / Angles.DegreesToRadians / 2.0;
            double end = start + layout.GearToothAngleDeg;
            double angle = gearAngles[i + ncoef] - gearAngles[i];
            excess[i] = (angle - layout.GearToothAngleDeg) * 3600.0;
            rows.Add(new RangeSearchRow(start, end, angle));
        }

        int? found = FindSignChange(excess, layout.RangeCandidates);
        if (found is not int first)
            return (rows, null); // "MESHING IS DISCONTINOUS"

        double emax = 0.0, emin = 0.0;
        for (int j = 1; j <= ncoef; j++)
        {
            double e = kinematicErrors[first + j - 1];
            if (e < emin) emin = e;
            if (e > emax) emax = e;
        }
        return (rows, new WorkingRange(gearAngles[first], gearAngles[first + ncoef], emax - emin));
    }

    /// <summary>
    /// Lines 166-176: the first I where ERROR goes from positive to non-positive, moved back by one
    /// when the previous value is closer to zero. Null when there is no such change (the Fortran
    /// falls out of DO 65 to "MESHING IS DISCONTINOUS").
    /// </summary>
    private static int? FindSignChange(double[] excess, int count)
    {
        for (int i = 2; i <= count; i++)
        {
            double previous = excess[i - 1], current = excess[i];
            if (previous > 0.0 && current <= 0.0)
                return Math.Abs(previous) < Math.Abs(current) ? i - 1 : i;
        }
        return null;
    }
}
