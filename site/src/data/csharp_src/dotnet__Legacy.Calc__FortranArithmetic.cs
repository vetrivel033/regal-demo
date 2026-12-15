namespace Legacy.Calc;

/// <summary>
/// The two places where Fortran's own arithmetic rules differ from what a C# reader would assume.
/// Each is used only where the original source relies on it, so the conversion stays bit-faithful.
/// </summary>
public static class FortranArithmetic
{
    /// <summary>
    /// Fortran FLOAT(I): converts an INTEGER to default REAL, which is single precision (REAL*4),
    /// even under IMPLICIT REAL*8. gfortran then widens the REAL*4 to REAL*8 when it is mixed with
    /// double values (checked with -fdump-tree-original: "(real(kind=8)) (real(kind=4)) n1").
    /// Exact for |value| &lt;= 2^24; above that it rounds, exactly as the Fortran does.
    /// </summary>
    public static double Float(int value) => (float)value;

    /// <summary>
    /// Assignment of a REAL*8 expression to an INTEGER variable (e.g. NCOEF = ... at line 93):
    /// truncation toward zero. For NaN or values outside the INTEGER*4 range gfortran on x86-64 emits
    /// cvttsd2si, which yields -2147483648; .NET's own conversion is platform dependent there, so this
    /// is spelled out. Only reached with invalid inputs (zero step or zero teeth give +Infinity).
    /// </summary>
    public static int ToInteger(double value) =>
        double.IsNaN(value) || value >= 2147483648.0 || value <= -2147483649.0
            ? int.MinValue
            : (int)value;
}
