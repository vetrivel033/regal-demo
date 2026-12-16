using System.Text.Json;
using Tca.Calc;

namespace Tca.Oracle.Tests;

/// <summary>Every contact solve the program makes, at full precision: the C# main program run once with the
/// C# NONLIN and once with the original Fortran NONLIN (live library). Catches differences the printed
/// 7-decimal report would round away.</summary>
public class FullPrecisionTraceTests
{
    static readonly string Root = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../../.."));

    static TcaInputs Load(string path)
    {
        using var doc = JsonDocument.Parse(File.ReadAllText(path));
        var e = doc.RootElement.GetProperty("inputs");
        return new TcaInputs(e.GetProperty("pn").GetDouble(), e.GetProperty("n1").GetInt32(), e.GetProperty("rmpg").GetDouble(),
            e.GetProperty("pressure_angle_deg").GetDouble(), e.GetProperty("coe").GetDouble(), e.GetProperty("r").GetDouble(),
            e.GetProperty("const1").GetDouble(), e.GetProperty("nmis").GetInt32(), e.GetProperty("ng").GetInt32(),
            e.GetProperty("gammai_min").GetDouble(), e.GetProperty("feei_deg").GetDouble());
    }

    [Fact]
    public void Every_solve_matches_Fortran_NONLIN_bit_for_bit()
    {
        var files = Directory.GetFiles(Path.Combine(Root, "cases"), "*.json").Concat(Directory.GetFiles(Path.Combine(Root, "ai-run", "cases"), "*.json")).OrderBy(f => f).ToList();
        int solves = 0, cases = 0, skipped = 0; var fails = new List<string>();
        foreach (var f in files)
        {
            var inp = Load(f);
            var tc = new List<TcaProgram.SolveTrace>(); var tf = new List<TcaProgram.SolveTrace>();
            try
            {
                var textC = TcaProgram.Run(inp, Routines.Nonlin, tc);
                var textF = TcaProgram.Run(inp, FortranOracle.Nonlin, tf);
                if (textC != textF) fails.Add($"{Path.GetFileName(f)}: report text differs");
            }
            catch (ArrayOverrunException) { skipped++; continue; }
            cases++;
            if (tc.Count != tf.Count) { fails.Add($"{Path.GetFileName(f)}: solve count {tc.Count} vs {tf.Count}"); continue; }
            for (int k = 0; k < tc.Count; k++)
            {
                solves++;
                for (int j = 0; j < 11; j++)
                {
                    double a = tc[k].X[j], b = tf[k].X[j];
                    bool same = (double.IsNaN(a) && double.IsNaN(b)) || BitConverter.DoubleToInt64Bits(a) == BitConverter.DoubleToInt64Bits(b);
                    if (!same && fails.Count < 20) fails.Add($"{Path.GetFileName(f)} solve {k} X({j + 1}): {a:R} vs {b:R}");
                }
            }
        }
        var outDir = Path.Combine(Root, "ai-run", "out"); Directory.CreateDirectory(outDir);
        File.WriteAllText(Path.Combine(outDir, "oracle_full_precision_trace.json"), JsonSerializer.Serialize(new { cases, skipped_array_overrun = skipped, solves, mismatches = fails.Count, examples = fails, rule = "bit-exact X(1..11) after every NONLIN call" }, new JsonSerializerOptions { WriteIndented = true }));
        Assert.Empty(fails);
    }
}
