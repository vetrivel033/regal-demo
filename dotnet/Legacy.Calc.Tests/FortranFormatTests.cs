using System.Globalization;
using Legacy.Runner;

namespace Legacy.Calc.Tests;

/// <summary>
/// F-editing must print exactly what gfortran prints. Fixture: Fixtures/gfortran_fedit.txt,
/// produced by pipeline/fedit_reference.py (gfortran, same flags as the baseline).
/// </summary>
public class FortranFormatTests
{
    public static IEnumerable<object[]> Formats() => new[]
    {
        new object[] { 1, 15, 7 }, new object[] { 2, 7, 2 }, new object[] { 3, 4, 2 }, new object[] { 4, 5, 1 },
    };

    [Theory]
    [MemberData(nameof(Formats))]
    public void Matches_gfortran_for_every_fixture_value(int column, int width, int decimals)
    {
        var lines = File.ReadAllLines(Path.Combine(AppContext.BaseDirectory, "Fixtures", "gfortran_fedit.txt"));
        Assert.True(lines.Length > 12000);
        var failures = new List<string>();
        foreach (var line in lines)
        {
            var parts = line.Split('|');
            double v = BitConverter.Int64BitsToDouble(long.Parse(parts[0], NumberStyles.HexNumber));
            string actual = FortranFormat.F(v, width, decimals);
            if (actual != parts[column])
                failures.Add($"{parts[0]} F{width}.{decimals}: gfortran '{parts[column]}' csharp '{actual}'");
        }
        Assert.True(failures.Count == 0, string.Join("\n", failures.Take(20)));
    }

    [Theory]
    [InlineData(double.NaN, 15, 7, "            NaN")]
    [InlineData(double.PositiveInfinity, 7, 2, "    Inf")]
    [InlineData(1e7, 15, 7, "***************")]
    [InlineData(-0.5, 4, 2, "-.50")]
    [InlineData(0.125, 7, 2, "   0.12")]
    public void Edge_cases(double value, int width, int decimals, string expected) =>
        Assert.Equal(expected, FortranFormat.F(value, width, decimals));
}
