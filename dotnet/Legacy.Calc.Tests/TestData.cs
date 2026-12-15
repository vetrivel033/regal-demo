using System.Globalization;
using System.Text.Json;
using Legacy.Calc;
using Legacy.Runner;

namespace Legacy.Calc.Tests;

/// <summary>Locates the repository's case files and Fortran evidence (out/fortran, out/routine_reference.json).</summary>
internal static class TestData
{
    public static string RepoRoot { get; } = FindRepoRoot();

    private static string FindRepoRoot()
    {
        var dir = new DirectoryInfo(AppContext.BaseDirectory);
        while (dir is not null && !(Directory.Exists(Path.Combine(dir.FullName, "cases"))
                                    && Directory.Exists(Path.Combine(dir.FullName, "out", "fortran"))))
            dir = dir.Parent;
        return dir?.FullName ?? throw new DirectoryNotFoundException("repository root (cases/ and out/fortran/) not found");
    }

    public static string CasePath(string caseId) => Path.Combine(RepoRoot, "cases", caseId + ".json");

    public static GearPairInputs Inputs(string caseId) => CaseFile.Load(CasePath(caseId));

    public static IEnumerable<string> AllCaseIds() =>
        Directory.GetFiles(Path.Combine(RepoRoot, "cases"), "*.json")
            .Select(Path.GetFileNameWithoutExtension).OfType<string>().Order(StringComparer.Ordinal);

    public static JsonElement FortranResult(string caseId) =>
        JsonDocument.Parse(File.ReadAllText(Path.Combine(RepoRoot, "out", "fortran", caseId + ".json"))).RootElement;

    /// <summary>Numeric outputs of the Fortran run, as parsed by pipeline/parse_output.py (non-finite values skipped).</summary>
    public static Dictionary<string, double> FortranNumericOutputs(string caseId)
    {
        var result = new Dictionary<string, double>();
        foreach (var p in FortranResult(caseId).GetProperty("outputs").EnumerateObject())
            if (p.Value.ValueKind == JsonValueKind.Number)
                result[p.Name] = p.Value.GetDouble();
        return result;
    }

    public static JsonElement RoutineReference(string caseId) =>
        JsonDocument.Parse(File.ReadAllText(Path.Combine(RepoRoot, "out", "routine_reference.json")))
            .RootElement.GetProperty("cases").GetProperty(caseId).GetProperty("values");

    public static JsonElement RoutineReferenceRoot() =>
        JsonDocument.Parse(File.ReadAllText(Path.Combine(RepoRoot, "out", "routine_reference.json"))).RootElement;

    /// <summary>A REAL*8 printed by the Fortran driver as Z16 (exact bit pattern).</summary>
    public static double Hex(JsonElement values, string key) =>
        BitConverter.Int64BitsToDouble(long.Parse(values.GetProperty(key).GetString()!, NumberStyles.HexNumber));

    /// <summary>
    /// Tolerance rule (ledger ruling): Fortran values in out/fortran are print-rounded, so a C# value
    /// passes when it is within max(1e-9 relative, half a unit in the last printed place) of the
    /// printed Fortran value.
    /// </summary>
    public static void AssertMatchesPrinted(double fortranPrinted, double csharp, int printedDecimals, string key)
    {
        double halfUlpPrinted = 0.5 * Math.Pow(10, -printedDecimals) * (1 + 1e-9);
        double tolerance = Math.Max(1e-9 * Math.Abs(fortranPrinted), halfUlpPrinted);
        double diff = Math.Abs(fortranPrinted - csharp);
        Assert.True(diff <= tolerance,
            $"{key}: fortran={fortranPrinted.ToString("R", CultureInfo.InvariantCulture)} " +
            $"csharp={csharp.ToString("R", CultureInfo.InvariantCulture)} diff={diff:E3} tol={tolerance:E3}");
    }

    /// <summary>Bit-for-bit equality, reported with both values.</summary>
    public static void AssertBitExact(double expected, double actual, string key) =>
        Assert.True(BitConverter.DoubleToInt64Bits(expected) == BitConverter.DoubleToInt64Bits(actual),
            $"{key}: fortran={expected:R} ({BitConverter.DoubleToInt64Bits(expected):X16}) " +
            $"csharp={actual:R} ({BitConverter.DoubleToInt64Bits(actual):X16})");
}
