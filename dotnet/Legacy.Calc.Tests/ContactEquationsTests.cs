using Legacy.Calc;

namespace Legacy.Calc.Tests;

/// <summary>
/// FUNC (lines 197-250): the five contact equations, evaluated at a fixed, non-converged point
/// and compared bit for bit with the original subroutine (pipeline/routine_reference.py).
/// </summary>
public class ContactEquationsTests
{
    internal static ContactEquations ForReference(string caseId)
    {
        var root = TestData.RoutineReferenceRoot();
        var inputs = TestData.Inputs(caseId);
        var equations = new ContactEquations(new GearGeometry(inputs));
        double gamma = root.GetProperty("misalignment_arcmin").GetDouble() / 60.0 * Angles.DegreesToRadians;
        equations.SetMisalignment(MisalignmentMatrix.Create(inputs.CrossedAxes, gamma));
        equations.SetPinionRotation(root.GetProperty("pinion_angle_deg").GetDouble() * Angles.DegreesToRadians);
        return equations;
    }

    [Theory]
    [InlineData("anchor_intersecting_5min")]
    [InlineData("anchor_crossed_5min")]
    public void Evaluate_matches_Fortran_FUNC_bit_for_bit(string caseId)
    {
        var reference = TestData.RoutineReference(caseId);
        var equations = ForReference(caseId);
        var x = TestData.RoutineReferenceRoot().GetProperty("func_point").EnumerateArray().Select(v => v.GetDouble()).ToArray();
        var y = new double[5];

        equations.Evaluate(x, y);

        for (int i = 1; i <= 5; i++)
            TestData.AssertBitExact(TestData.Hex(reference, $"func.y[{i}]"), y[i - 1], $"Y({i})");
        TestData.AssertBitExact(TestData.Hex(reference, "func.x[10]"), equations.PinionContactRadius, "X(10)");
        TestData.AssertBitExact(TestData.Hex(reference, "func.x[11]"), equations.GearContactRadius, "X(11)");
    }
}
