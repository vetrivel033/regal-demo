namespace Legacy.Calc;

/// <summary>
/// Fixed geometry of the gear pair, derived once from the inputs. These are the values the Fortran
/// keeps in COMMON /BLOCA2/ and never changes after the set-up section (lines 60-92).
/// </summary>
public sealed class GearGeometry
{
    public GearGeometry(GearPairInputs inputs)
    {
        double dr = Angles.DegreesToRadians;
        GearRatio = inputs.GearRatio;
        PressureAngle = inputs.PressureAngleDeg * dr;                 // RKSI = 20.D0*DR (line 63)
        GeneratingRadius = inputs.GeneratingRadius;                    // R
        CrowningConstant = inputs.CrowningConstant;                    // CONST(1)
        // Line 88: RP = FLOAT(N1)/2./PN. FLOAT() and the literal "2." are single precision, so the
        // halving is a REAL*4 division; the result is widened before dividing by PN (REAL*8).
        float halfTeeth = (float)inputs.PinionTeeth / 2f;
        PinionPitchRadius = halfTeeth / inputs.DiametralPitch;
        GearPitchRadius = PinionPitchRadius * GearRatio;               // RG = RP*RMPG
        CenterDistance = (PinionPitchRadius + GearPitchRadius) * inputs.CenterDistanceCoefficient; // C
        CosPressureAngle = Math.Cos(PressureAngle);                    // CK
        SinPressureAngle = Math.Sin(PressureAngle);                    // SK
    }

    /// <summary>RMPG: gear teeth / pinion teeth.</summary>
    public double GearRatio { get; }

    /// <summary>RKSI: pressure angle (radians).</summary>
    public double PressureAngle { get; }

    /// <summary>CK = cos(RKSI).</summary>
    public double CosPressureAngle { get; }

    /// <summary>SK = sin(RKSI).</summary>
    public double SinPressureAngle { get; }

    /// <summary>RP: pinion pitch radius (inches).</summary>
    public double PinionPitchRadius { get; }

    /// <summary>RG: gear pitch radius (inches).</summary>
    public double GearPitchRadius { get; }

    /// <summary>C: operating centre distance (inches).</summary>
    public double CenterDistance { get; }

    /// <summary>R: radius of the axis used to generate the crowned pinion surface (inches).</summary>
    public double GeneratingRadius { get; }

    /// <summary>CONST(1): coefficient of the predesigned parabolic kinematic error function.</summary>
    public double CrowningConstant { get; }
}
