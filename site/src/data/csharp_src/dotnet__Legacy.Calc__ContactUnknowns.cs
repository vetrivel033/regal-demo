namespace Legacy.Calc;

/// <summary>
/// Positions of the five unknowns of the contact equations in the solver vector.
/// The Fortran keeps them in X(1)..X(5) of COMMON /BLOCA1/; here they are indices 0..4.
/// </summary>
public static class ContactUnknowns
{
    /// <summary>X(1): axial coordinate of the contact point on the gear (ZG).</summary>
    public const int GearAxialPosition = 0;

    /// <summary>X(2): gear involute surface parameter.</summary>
    public const int GearSurfaceParameter = 1;

    /// <summary>X(3): gear rotation angle (radians), before subtracting the zero-rotation reference.</summary>
    public const int GearRotation = 2;

    /// <summary>X(4): angular parameter of the pinion's generating surface about the axis of radius R.</summary>
    public const int PinionCrowningAngle = 3;

    /// <summary>X(5): pinion surface parameter (FEEP in the source comments).</summary>
    public const int PinionParameter = 4;

    /// <summary>Number of unknowns and equations (NE = 5, line 50).</summary>
    public const int Count = 5;
}
