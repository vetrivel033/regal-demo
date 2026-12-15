namespace Legacy.Calc;

/// <summary>Result of a Newton solve. The legacy program ignores it; it is reported for diagnostics.</summary>
/// <param name="Converged">True when every residual reached the tolerance.</param>
/// <param name="Iterations">Number of Newton iterations started (each evaluates F once at the current point).</param>
public sealed record NewtonOutcome(bool Converged, int Iterations);

/// <summary>
/// Subroutine NONLIN (lines 252-288): Newton-Raphson with a one-sided finite-difference Jacobian.
/// </summary>
/// <remarks>
/// Same algorithm and order of operations as the Fortran, including its quirks:
/// the step for column j is |x_j| * relativeStep (relativeStep itself when x_j is exactly zero) and is
/// taken backwards (x_j - step); the Jacobian is factorised by <see cref="LuDecomposition"/> whose
/// condition estimate is computed but not used; when the iteration limit is reached the solver returns
/// silently with the last update applied (the outcome says so; the legacy program does not check).
/// </remarks>
public sealed class NewtonSolver
{
    private readonly int _maxIterations;
    private readonly double _tolerance;
    private readonly double _relativeStep;

    /// <param name="maxIterations">NC = 100 (line 45).</param>
    /// <param name="tolerance">EPSI = 1.D-12 (line 47): every |F_j| must be at or below it.</param>
    /// <param name="relativeStep">DELTA = 1.D-3 (line 46): relative finite-difference step.</param>
    public NewtonSolver(int maxIterations = 100, double tolerance = 1e-12, double relativeStep = 1e-3)
    {
        _maxIterations = maxIterations;
        _tolerance = tolerance;
        _relativeStep = relativeStep;
    }

    /// <summary>Solves in place, starting from the values in <paramref name="unknowns"/>.</summary>
    public NewtonOutcome Solve(INonlinearSystem system, double[] unknowns)
    {
        int n = system.Size;
        var residuals = new double[n];   // Y
        var perturbed = new double[n];   // Y after a perturbed evaluation
        var jacobian = new double[n, n]; // A

        for (int iteration = 1; iteration <= _maxIterations; iteration++)
        {
            system.Evaluate(unknowns, residuals);
            if (residuals.All(r => !(Math.Abs(r) > _tolerance)))
                return new NewtonOutcome(Converged: true, Iterations: iteration);

            for (int j = 0; j < n; j++)
            {
                double step = unknowns[j] == 0.0 ? _relativeStep : Math.Abs(unknowns[j]) * _relativeStep;
                double saved = unknowns[j];
                unknowns[j] = unknowns[j] - step;
                system.Evaluate(unknowns, perturbed);
                unknowns[j] = saved;
                for (int k = 0; k < n; k++)
                    jacobian[k, j] = (residuals[k] - perturbed[k]) / step;
            }

            var correction = LuDecomposition.Decompose(jacobian).Solve(residuals.Select(r => -r).ToArray());
            for (int j = 0; j < n; j++)
                unknowns[j] = unknowns[j] + correction[j];
        }
        return new NewtonOutcome(Converged: false, Iterations: _maxIterations);
    }
}
