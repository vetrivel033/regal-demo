namespace Legacy.Calc;

/// <summary>A square system of equations F(x) = 0, as solved by <see cref="NewtonSolver"/>.</summary>
public interface INonlinearSystem
{
    /// <summary>Number of unknowns and equations.</summary>
    int Size { get; }

    /// <summary>Writes F(<paramref name="unknowns"/>) into <paramref name="residuals"/>.</summary>
    void Evaluate(double[] unknowns, double[] residuals);
}
