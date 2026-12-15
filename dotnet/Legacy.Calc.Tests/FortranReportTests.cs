using Legacy.Calc;
using Legacy.Runner;

namespace Legacy.Calc.Tests;

/// <summary>
/// The report the runner prints must be the text the Fortran program printed, byte for byte,
/// for every case the Fortran completed (exit code 0).
/// </summary>
public class FortranReportTests
{
    public static IEnumerable<object[]> CompletedCases() =>
        TestData.AllCaseIds()
            .Where(id => TestData.FortranResult(id).GetProperty("exit_code").GetInt32() == 0)
            .Select(id => new object[] { id });

    [Theory]
    [MemberData(nameof(CompletedCases))]
    public void Report_is_identical_to_Fortran_stdout(string caseId)
    {
        string fortran = TestData.FortranResult(caseId).GetProperty("stdout").GetString()!;
        string csharp = FortranReport.Render(new KinematicErrorCalculator().Calculate(TestData.Inputs(caseId)));
        if (csharp == fortran)
            return;
        var f = fortran.Split('\n');
        var c = csharp.Split('\n');
        int i = 0;
        while (i < Math.Min(f.Length, c.Length) && f[i] == c[i]) i++;
        Assert.Fail($"first difference at line {i + 1}:\n fortran: '{(i < f.Length ? f[i] : "<eof>")}'\n csharp:  '{(i < c.Length ? c[i] : "<eof>")}'");
    }
}
