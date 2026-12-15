using Legacy.Calc;

namespace Legacy.Calc.Tests;

/// <summary>
/// NONLIN (lines 252-288): Newton-Raphson on the contact equations from the main program's
/// starting point, compared bit for bit with the original subroutine (pipeline/routine_reference.py).
/// </summary>
public class NewtonSolverTests
{
    [Theory]
    [InlineData("anchor_intersecting_5min")]
    [InlineData("anchor_crossed_5min")]
    public void Solve_matches_Fortran_NONLIN_bit_for_bit(string caseId)
    {
        var reference = TestData.RoutineReference(caseId);
        var inputs = TestData.Inputs(caseId);
        var geometry = new GearGeometry(inputs);
        var equations = ContactEquationsTests.ForReference(caseId);
        double pinionAngle = TestData.RoutineReferenceRoot().GetProperty("pinion_angle_deg").GetDouble() * Angles.DegreesToRadians;
        var x = new double[5];
        x[ContactUnknowns.PinionParameter] = Math.Asin(geometry.PinionPitchRadius * pinionAngle * geometry.SinPressureAngle / geometry.GeneratingRadius);
        x[ContactUnknowns.GearSurfaceParameter] = pinionAngle / geometry.GearRatio;

        var outcome = new NewtonSolver().Solve(equations, x);

        Assert.True(outcome.Converged);
        for (int i = 1; i <= 5; i++)
            TestData.AssertBitExact(TestData.Hex(reference, $"nonlin.x[{i}]"), x[i - 1], $"X({i})");
        TestData.AssertBitExact(TestData.Hex(reference, "nonlin.x[10]"), equations.PinionContactRadius, "X(10)");
        TestData.AssertBitExact(TestData.Hex(reference, "nonlin.x[11]"), equations.GearContactRadius, "X(11)");
    }

    [Fact]
    public void Solve_returns_not_converged_when_iterations_run_out()
    {
        var x = new double[] { 1.0 };
        var outcome = new NewtonSolver(maxIterations: 3).Solve(new NoRoot(), x);
        Assert.False(outcome.Converged);
        Assert.Equal(3, outcome.Iterations);
    }

    /// <summary>f(x) = x^2 + 1 has no real root, so Newton never converges.</summary>
    private sealed class NoRoot : INonlinearSystem
    {
        public int Size => 1;
        public void Evaluate(double[] unknowns, double[] residuals) => residuals[0] = unknowns[0] * unknowns[0] + 1.0;
    }
}
