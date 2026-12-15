namespace Legacy.Calc;

/// <summary>Everything Program I computes for one set of inputs.</summary>
/// <param name="CenterDistanceCoefficient">COE, echoed in each block header.</param>
/// <param name="Misalignments">One entry per misalignment angle (DO 15 LL=1,NG).</param>
public sealed record KinematicErrorResult(
    double CenterDistanceCoefficient,
    IReadOnlyList<MisalignmentResult> Misalignments);

/// <summary>Results for one misalignment angle: one iteration of the Fortran DO 15 loop.</summary>
/// <param name="MisalignmentArcmin">GAMMA as printed in the block header (arc minutes).</param>
/// <param name="CrossedAxes">True for NMIS = 1 (header says CROSSING), otherwise INTERSECTING.</param>
/// <param name="MeshTable">The contact table: one row per pinion position (Fortran FORMAT 40).</param>
/// <param name="RangeSearch">The "find the working range for one tooth" rows (FORMAT 60).</param>
/// <param name="WorkingRange">The working range and maximum kinematic error (FORMAT 80), or null when the
/// program reports "MESHING IS DISCONTINOUS" (FORMAT 70).</param>
/// <param name="ReferencePassSkipped">True only when the table has no pinion positions (N &lt; 1). The legacy
/// program then never solves the zero-rotation reference contact, so its first pass falls through to the
/// range search and the range section is reported twice. Not reachable with sensible inputs; kept so the
/// conversion is faithful.</param>
public sealed record MisalignmentResult(
    double MisalignmentArcmin,
    bool CrossedAxes,
    IReadOnlyList<MeshTableRow> MeshTable,
    IReadOnlyList<RangeSearchRow> RangeSearch,
    WorkingRange? WorkingRange,
    bool ReferencePassSkipped = false);

/// <summary>One row of the contact table (X(7)..X(11) in the Fortran).</summary>
/// <param name="PinionAngleDeg">FEE1, pinion rotation (degrees).</param>
/// <param name="GearAngleDeg">FEE2, gear rotation relative to the zero-rotation reference (degrees).</param>
/// <param name="KinematicErrorArcsec">K-ERROR, (FEE2 - FEE1/RMPG) in arc seconds.</param>
/// <param name="PinionContactRadius">RP column: distance of the contact point from the pinion axis.</param>
/// <param name="GearContactRadius">RG column: distance of the contact point from the gear axis.</param>
public sealed record MeshTableRow(
    double PinionAngleDeg,
    double GearAngleDeg,
    double KinematicErrorArcsec,
    double PinionContactRadius,
    double GearContactRadius);

/// <summary>One candidate working range: the gear rotation between two table positions one tooth apart.</summary>
/// <param name="StartDeg">X(7) of FORMAT 60: start of the candidate range (pinion angle / 2, degrees).</param>
/// <param name="EndDeg">X(8) of FORMAT 60: StartDeg + one gear tooth angle FII.</param>
/// <param name="GearRotationDeg">ANGLE: gear rotation across the candidate range (degrees).</param>
public sealed record RangeSearchRow(double StartDeg, double EndDeg, double GearRotationDeg);

/// <summary>The working range found for the gear tooth and the peak-to-peak kinematic error over it.</summary>
/// <param name="StartDeg">Z(I): gear angle at the start of the working range (degrees).</param>
/// <param name="EndDeg">Z(KK): gear angle at the end of the working range (degrees).</param>
/// <param name="MaxKinematicErrorArcsec">ET = EMAX - EMIN over the range (arc seconds).</param>
public sealed record WorkingRange(double StartDeg, double EndDeg, double MaxKinematicErrorArcsec);
