using System.Text.Json;
using Legacy.Calc;

namespace Legacy.Calc.Tests;

/// <summary>
/// DECOMP and SOLVE (tca_program1.f lines 292-478), checked bit for bit against the original
/// subroutines run by pipeline/routine_reference.py on a fixed 5x5 system.
/// </summary>
public class LuDecompositionTests
{
    private static (double[,] A, double[] B, JsonElement Ref) Reference()
    {
        var root = TestData.RoutineReferenceRoot();
        var rows = root.GetProperty("lu_matrix").EnumerateArray().Select(r => r.EnumerateArray().Select(v => v.GetDouble()).ToArray()).ToArray();
        var a = new double[5, 5];
        for (int i = 0; i < 5; i++)
            for (int j = 0; j < 5; j++)
                a[i, j] = rows[i][j];
        var b = root.GetProperty("lu_rhs").EnumerateArray().Select(v => v.GetDouble()).ToArray();
        return (a, b, TestData.RoutineReference("anchor_intersecting_5min"));
    }

    [Fact]
    public void Decompose_matches_Fortran_DECOMP_bit_for_bit()
    {
        var (a, _, reference) = Reference();
        var lu = LuDecomposition.Decompose(a);

        TestData.AssertBitExact(TestData.Hex(reference, "decomp.cond[0]"), lu.ConditionEstimate, "COND");
        for (int i = 1; i <= 5; i++)
            for (int j = 1; j <= 5; j++)
                TestData.AssertBitExact(TestData.Hex(reference, $"decomp.a[{10 * i + j}]"), lu.Factors[i - 1, j - 1], $"A({i},{j})");
        for (int k = 1; k <= 4; k++)
            Assert.Equal(reference.GetProperty($"decomp.ipvt[{k}]").GetInt32(), lu.Pivots[k - 1] + 1);
        Assert.Equal(reference.GetProperty("decomp.ipvt[5]").GetInt32(), lu.PermutationSign);
    }

    [Fact]
    public void Solve_matches_Fortran_SOLVE_bit_for_bit()
    {
        var (a, b, reference) = Reference();
        var x = LuDecomposition.Decompose(a).Solve(b);
        for (int i = 1; i <= 5; i++)
            TestData.AssertBitExact(TestData.Hex(reference, $"solve.b[{i}]"), x[i - 1], $"B({i})");
    }

    [Fact]
    public void Decompose_does_not_modify_its_input()
    {
        var (a, _, _) = Reference();
        var copy = (double[,])a.Clone();
        LuDecomposition.Decompose(a);
        Assert.Equal(copy, a);
    }
}
