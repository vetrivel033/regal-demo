using System.Globalization;
using Legacy.Calc;

namespace Legacy.Calc.Tests;

/// <summary>
/// The main program (lines 23-195) for the two anchor cases: every value the Fortran printed
/// (out/fortran/&lt;case&gt;.json, parsed by pipeline/parse_output.py) is compared with the C# result.
/// Tolerance: max(1e-9 relative, half a unit in the last printed place) -- see TestData.AssertMatchesPrinted.
/// </summary>
public class KinematicErrorCalculatorTests
{
    private const int TableDecimals = 7;  // F15.7
    private const int RangeDecimals = 2;  // F7.2
    private const int HeaderDecimals = 1; // F5.1

    [Theory]
    [InlineData("anchor_intersecting_5min", 2.0360702)]
    [InlineData("anchor_crossed_5min", 1.2096720)]
    public void Maximum_kinematic_error_matches_the_published_anchor(string caseId, double fortranMaxKe)
    {
        var result = new KinematicErrorCalculator().Calculate(TestData.Inputs(caseId));
        var range = result.Misalignments[1].WorkingRange;
        Assert.NotNull(range);
        TestData.AssertMatchesPrinted(fortranMaxKe, range.MaxKinematicErrorArcsec, TableDecimals, "g1.max_kinematic_error_s");
    }

    [Theory]
    [InlineData("anchor_intersecting_5min")]
    [InlineData("anchor_crossed_5min")]
    public void Every_printed_value_matches_Fortran(string caseId)
    {
        var all = TestData.FortranNumericOutputs(caseId);
        // Parser health counters (pipeline/parse_output.py); like pipeline/compare.py, they must be exactly 0.
        var counters = all.Where(kv => kv.Key.EndsWith(".unparsed_rows", StringComparison.Ordinal)
                                    || kv.Key.EndsWith(".duplicate_keys", StringComparison.Ordinal)).ToList();
        Assert.NotEmpty(counters);
        foreach (var (key, value) in counters)
            Assert.True(value == 0.0, $"{key} = {value}, expected 0");
        var counterKeys = counters.Select(kv => kv.Key).ToHashSet();
        var fortran = all.Where(kv => !counterKeys.Contains(kv.Key)).ToDictionary(kv => kv.Key, kv => kv.Value);
        var csharp = Flatten(new KinematicErrorCalculator().Calculate(TestData.Inputs(caseId)));

        Assert.Equal(fortran.Keys.Order(StringComparer.Ordinal), csharp.Keys.Order(StringComparer.Ordinal));
        foreach (var (key, (value, decimals)) in csharp)
            TestData.AssertMatchesPrinted(fortran[key], value, decimals, key);
    }

    /// <summary>
    /// Mirrors the key scheme of pipeline/parse_output.py. Row keys use the Fortran-printed (rounded)
    /// pinion angle, as the parser does.
    /// </summary>
    private static Dictionary<string, (double Value, int Decimals)> Flatten(KinematicErrorResult result)
    {
        var map = new Dictionary<string, (double, int)>();
        for (int g = 0; g < result.Misalignments.Count; g++)
        {
            var block = result.Misalignments[g];
            string p = $"g{g}.";
            map[p + "misalignment_arcmin"] = (block.MisalignmentArcmin, HeaderDecimals);
            map[p + "working_range_found"] = (block.WorkingRange is null ? 0.0 : 1.0, 0);
            foreach (var row in block.MeshTable)
            {
                string k = Key(row.PinionAngleDeg, TableDecimals);
                map[$"{p}fee2[{k}]"] = (row.GearAngleDeg, TableDecimals);
                map[$"{p}ke[{k}]"] = (row.KinematicErrorArcsec, TableDecimals);
                map[$"{p}rp[{k}]"] = (row.PinionContactRadius, TableDecimals);
                map[$"{p}rg[{k}]"] = (row.GearContactRadius, TableDecimals);
            }
            foreach (var row in block.RangeSearch)
                map[$"{p}angle[{Key(row.StartDeg, RangeDecimals)}]"] = (row.GearRotationDeg, TableDecimals);
            if (block.WorkingRange is { } w)
            {
                map[p + "range_lo_deg"] = (w.StartDeg, RangeDecimals);
                map[p + "range_hi_deg"] = (w.EndDeg, RangeDecimals);
                map[p + "max_kinematic_error_s"] = (w.MaxKinematicErrorArcsec, TableDecimals);
            }
        }
        return map;
    }

    /// <summary>Python repr of the value as printed with the given decimals (e.g. -18.0, 0.5).</summary>
    private static string Key(double value, int decimals)
    {
        double printed = double.Parse(Legacy.Runner.FortranFormat.F(value, 15, decimals), CultureInfo.InvariantCulture);
        string s = printed.ToString("R", CultureInfo.InvariantCulture);
        return s.Contains('.') || s.Contains('E') ? s : s + ".0";
    }

    [Fact]
    public void Table_larger_than_the_legacy_arrays_is_rejected_instead_of_overrunning_memory()
    {
        var ex = Assert.Throws<TableCapacityExceededException>(
            () => new KinematicErrorCalculator().Calculate(TestData.Inputs("invalid_step_tiny")));
        Assert.Contains("99", ex.Message);
    }

    [Fact]
    public void No_misalignment_angles_gives_no_blocks()
    {
        var result = new KinematicErrorCalculator().Calculate(TestData.Inputs("invalid_no_angles"));
        Assert.Empty(result.Misalignments);
    }
}
