namespace Legacy.Calc;

/// <summary>
/// The inputs need a longer table than the legacy program's arrays hold (DIMENSION Z(99), ERR(99),
/// ERROR(99), line 24). The Fortran does not check this and writes past the arrays (with gfortran it
/// corrupts memory and crashes); the conversion refuses the inputs instead.
/// </summary>
public sealed class TableCapacityExceededException : Exception
{
    public TableCapacityExceededException(int required, int capacity)
        : base($"The pinion step gives {required} table positions; the legacy program's arrays " +
               $"(DIMENSION Z({capacity}), ERR({capacity}), ERROR({capacity})) hold at most {capacity}. " +
               "The original program overruns these arrays for such inputs, so no result is produced.")
    {
        Required = required;
        Capacity = capacity;
    }

    /// <summary>Number of table positions the inputs require (N).</summary>
    public int Required { get; }

    /// <summary>Array size of the original program (99).</summary>
    public int Capacity { get; }
}
