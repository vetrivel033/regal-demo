namespace Legacy.Calc;

/// <summary>Angle conversion constant of the original program.</summary>
public static class Angles
{
    /// <summary>DR = DATAN(1.D0)/45.D0 (line 51): radians per degree.</summary>
    public static readonly double DegreesToRadians = Math.Atan(1.0) / 45.0;
}
