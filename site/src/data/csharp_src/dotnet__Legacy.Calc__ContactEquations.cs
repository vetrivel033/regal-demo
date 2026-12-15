namespace Legacy.Calc;

/// <summary>
/// Subroutine FUNC (lines 197-250): the five equations that hold at the contact point of the crowned
/// pinion and the involute gear. At contact the position vectors (3 equations) and the surface normals
/// (2 independent equations) of pinion and gear must coincide in the fixed frame.
/// </summary>
/// <remarks>
/// The Fortran passes everything through COMMON blocks. Here the fixed geometry is a constructor
/// argument, the misalignment and the current pinion rotation are explicit setters, and the unknowns
/// and residuals are method arguments. The contact radii, which FUNC writes into X(10) and X(11) on
/// every call, are exposed as properties updated on every <see cref="Evaluate"/>.
/// </remarks>
public sealed class ContactEquations : INonlinearSystem
{
    private readonly GearGeometry _g;
    private double[,] _s = MisalignmentMatrix.Create(crossedAxes: false, angleRad: 0.0);
    private double _sinPinion; // SF
    private double _cosPinion = 1.0; // CF

    public ContactEquations(GearGeometry geometry) => _g = geometry;

    public int Size => ContactUnknowns.Count;

    /// <summary>X(10): distance of the contact point from the pinion axis, from the latest evaluation.</summary>
    public double PinionContactRadius { get; private set; }

    /// <summary>X(11): distance of the contact point from the gear axis, from the latest evaluation.</summary>
    public double GearContactRadius { get; private set; }

    /// <summary>Sets S, the misaligned-axis rotation (COMMON /BLOCA2/ S(3,3)).</summary>
    public void SetMisalignment(double[,] matrix) => _s = (double[,])matrix.Clone();

    /// <summary>Sets SF = sin(FEE1), CF = cos(FEE1) for the pinion rotation (main program lines 135-136).</summary>
    public void SetPinionRotation(double angleRad)
    {
        _sinPinion = Math.Sin(angleRad);
        _cosPinion = Math.Cos(angleRad);
    }

    public void Evaluate(double[] unknowns, double[] residuals)
    {
        double rp = _g.PinionPitchRadius, rg = _g.GearPitchRadius, rmpg = _g.GearRatio;
        double rksi = _g.PressureAngle, ck = _g.CosPressureAngle, r = _g.GeneratingRadius;

        double zg = unknowns[ContactUnknowns.GearAxialPosition];
        double u = unknowns[ContactUnknowns.GearSurfaceParameter];
        double gearRotation = unknowns[ContactUnknowns.GearRotation];
        double theta = unknowns[ContactUnknowns.PinionCrowningAngle];
        double feep = unknowns[ContactUnknowns.PinionParameter];

        // Predesigned parabolic kinematic error function EF and its derivative DEF.
        double ef = -_g.CrowningConstant * feep * feep / 2.0;
        double def = -_g.CrowningConstant * feep;

        double ct = Math.Cos(theta);
        double st = Math.Sin(theta);
        double cfee = Math.Cos(gearRotation);
        double sfee = Math.Sin(gearRotation);
        double cfek = Math.Cos(gearRotation + rksi);
        double sfek = Math.Sin(gearRotation + rksi);
        double gf = Math.Acos((1.0 + def * rmpg / (1.0 + rmpg)) * ck);
        double cfgk = Math.Cos(feep + gf - rksi);
        double sfgk = Math.Sin(feep + gf - rksi);
        double cfp = Math.Cos(feep);
        double sfp = Math.Sin(feep);
        double cfpg = Math.Cos(feep + gf);
        double sfpg = Math.Sin(feep + gf);
        double t3 = feep / rmpg + ef + rksi - gf;

        // Pinion generating profile, then swept about the axis at radius R (crowning).
        double x11 = -(rp + rg) * sfp + rg * sfgk + rg * t3 * ck * cfpg;
        double y11 = (rp + rg) * cfp - rg * cfgk + rg * t3 * ck * sfpg;
        double xp = x11 * ct + r * (ct - 1.0);
        double yp = y11;
        double zp = x11 * st + r * st;
        double nxp = cfpg * ct;
        double nyp = sfpg;
        double nzp = cfpg * st;

        // Involute gear surface and normal.
        double xg = rg * sfee + rg * u * ck * cfek;
        double yg = -rg * cfee + rg * u * ck * sfek;
        double nxg = cfek;
        double nyg = sfek;
        const double nzg = 0.0;

        double sf = _sinPinion, cf = _cosPinion;
        var s = _s;
        residuals[0] = cf * xp + sf * yp - s[0, 0] * xg - s[0, 1] * yg - s[0, 2] * zg;
        residuals[1] = cf * yp - sf * xp - s[1, 0] * xg - s[1, 1] * yg - s[1, 2] * zg - _g.CenterDistance;
        residuals[2] = zp - s[2, 0] * xg - s[2, 1] * yg - s[2, 2] * zg;
        residuals[3] = cf * nyp - sf * nxp - s[1, 0] * nxg - s[1, 1] * nyg - s[1, 2] * nzg;
        residuals[4] = nzp - s[2, 0] * nxg - s[2, 1] * nyg - s[2, 2] * nzg;

        PinionContactRadius = Math.Sqrt(xp * xp + yp * yp);
        GearContactRadius = Math.Sqrt(xg * xg + yg * yg);
    }
}
