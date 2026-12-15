namespace Legacy.Calc;

/// <summary>
/// The 3x3 rotation S that describes the misaligned gear axis (lines 98-124).
/// </summary>
public static class MisalignmentMatrix
{
    /// <summary>
    /// Identity, with the gear axis rotated by <paramref name="angleRad"/>: about the X axis for crossed
    /// axes (NMIS = 1), otherwise about the Y axis for intersecting axes.
    /// </summary>
    public static double[,] Create(bool crossedAxes, double angleRad)
    {
        double cg = Math.Cos(angleRad);
        double sg = Math.Sin(angleRad);
        var s = new double[3, 3] { { 1.0, 0.0, 0.0 }, { 0.0, 1.0, 0.0 }, { 0.0, 0.0, 1.0 } };
        if (crossedAxes)
        {
            s[0, 0] = cg;
            s[0, 2] = -sg;
            s[2, 0] = sg;
            s[2, 2] = cg;
        }
        else
        {
            s[1, 1] = cg;
            s[1, 2] = -sg;
            s[2, 1] = sg;
            s[2, 2] = cg;
        }
        return s;
    }
}
