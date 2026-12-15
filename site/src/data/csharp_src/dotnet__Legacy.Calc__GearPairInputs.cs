namespace Legacy.Calc;

/// <summary>
/// The problem definition of Program I: one immutable record holding every value the
/// Fortran listing assigns in its input block (tca_program1.f lines 55-80).
/// Property names are spelled out; the Fortran variable is given for each.
/// Field names in the case files (cases/*.json) are listed in brackets.
/// </summary>
/// <param name="DiametralPitch">PN, teeth per inch of pitch diameter [pn].</param>
/// <param name="PinionTeeth">N1, number of pinion teeth [n1].</param>
/// <param name="GearRatio">RMPG, gear teeth / pinion teeth [rmpg].</param>
/// <param name="PressureAngleDeg">RKSI in degrees (the program stores RKSI = value * DR) [pressure_angle_deg].</param>
/// <param name="CenterDistanceCoefficient">COE, centre distance = COE * (RP + RG) [coe].</param>
/// <param name="GeneratingRadius">R, radius of the axis used to generate the crowned pinion, inches [r].</param>
/// <param name="CrowningConstant">CONST(1), coefficient of the predesigned parabolic error function [const1].</param>
/// <param name="MisalignmentType">NMIS: 1 = crossed axes; any other value is treated as intersecting axes, as the
/// Fortran IF/ELSE does [nmis].</param>
/// <param name="MisalignmentCount">NG, number of misalignment angles simulated: 0, GAMMAI, ..., (NG-1)*GAMMAI [ng].</param>
/// <param name="MisalignmentStepArcmin">GAMMAI, misalignment increment in arc minutes [gammai_min].</param>
/// <param name="PinionStepDeg">FEEI in degrees (the program stores FEEI = value * DR) [feei_deg].</param>
public sealed record GearPairInputs(
    double DiametralPitch,
    int PinionTeeth,
    double GearRatio,
    double PressureAngleDeg,
    double CenterDistanceCoefficient,
    double GeneratingRadius,
    double CrowningConstant,
    int MisalignmentType,
    int MisalignmentCount,
    double MisalignmentStepArcmin,
    double PinionStepDeg)
{
    /// <summary>NMIS = 1: the gear axis is rotated about the X axis (crossed axes).</summary>
    public bool CrossedAxes => MisalignmentType == 1;

    /// <summary>The values hard-coded in the original listing (lines 60-78).</summary>
    public static GearPairInputs ListingDefaults { get; } = new(
        DiametralPitch: 10.0,
        PinionTeeth: 20,
        GearRatio: 2.0,
        PressureAngleDeg: 20.0,
        CenterDistanceCoefficient: 1.010,
        GeneratingRadius: 3.5e2,
        CrowningConstant: 2.0 * 3.929751681e-4,
        MisalignmentType: 2,
        MisalignmentCount: 2,
        MisalignmentStepArcmin: 5.0,
        PinionStepDeg: 1.0);
}
