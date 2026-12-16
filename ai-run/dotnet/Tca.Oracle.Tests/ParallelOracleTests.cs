using System.Text.Json;
using Tca.Calc;

namespace Tca.Oracle.Tests;

/// <summary>What happens when two callers use each version at the same time. The Fortran keeps its working
/// data in COMMON blocks (one copy per process); the C# keeps it in a state object per call. This records the
/// outcome; it does not assert on the Fortran, whose failures depend on thread timing.</summary>
public class ParallelOracleTests
{
    static readonly string OutDir = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../../out"));
    static bool Same(double a, double b) => (double.IsNaN(a) && double.IsNaN(b)) || BitConverter.DoubleToInt64Bits(a) == BitConverter.DoubleToInt64Bits(b);

    static (int calls, int wrong) Hammer(Action<TcaState> func, int threads, int perThread)
    {
        int wrong = 0;
        Parallel.For(0, threads, new ParallelOptions { MaxDegreeOfParallelism = threads }, t =>
        {
            var r = new Random(100 + t);
            for (int k = 0; k < perThread; k++)
            {
                var s = RoutineOracleTests.RandomState(r);
                // Expected answer: the C# routine on a private copy, computed before the shared call.
                var copy = Clone(s); Routines.Func(copy);
                func(s);
                bool ok = true;
                for (int i = 0; i < 5; i++) if (!Same(s.B1.Y[i], copy.B1.Y[i])) ok = false;
                if (!Same(s.B1.X[9], copy.B1.X[9]) || !Same(s.B1.X[10], copy.B1.X[10])) ok = false;
                if (!ok) Interlocked.Increment(ref wrong);
            }
        });
        return (threads * perThread, wrong);
    }

    static TcaState Clone(TcaState a)
    {
        var s = new TcaState();
        Array.Copy(a.B1.X, s.B1.X, 11);
        s.B1.Epsi = a.B1.Epsi; s.B1.Delta = a.B1.Delta; s.B1.Nc = a.B1.Nc; s.B1.Ne = a.B1.Ne; s.B1.Ndim = a.B1.Ndim;
        var p = a.B2; var q = s.B2;
        (q.Rksi, q.Rp, q.Rg, q.Rmpg, q.Dr, q.Ck, q.Sk, q.C, q.Sf, q.Cf, q.R) = (p.Rksi, p.Rp, p.Rg, p.Rmpg, p.Dr, p.Ck, p.Sk, p.C, p.Sf, p.Cf, p.R);
        Array.Copy(p.S, q.S, 9); Array.Copy(p.Const, q.Const, 9);
        return s;
    }

    [Fact]
    public void Two_callers_at_once()
    {
        const int threads = 2, perThread = 20000;
        var serial = Hammer(FortranOracle.Func, 1, threads * perThread);
        var fortran = Hammer(FortranOracle.Func, threads, perThread);
        var csharp = Hammer(Routines.Func, threads, perThread);
        Directory.CreateDirectory(OutDir);
        File.WriteAllText(Path.Combine(OutDir, "oracle_parallel.json"), JsonSerializer.Serialize(new
        {
            routine = "FUNC",
            fortran_one_caller = new { serial.calls, serial.wrong },
            fortran_two_callers = new { fortran.calls, fortran.wrong },
            csharp_two_callers = new { csharp.calls, csharp.wrong },
            note = "A call is wrong if its results differ, bit for bit, from the C# routine run alone on the same inputs. Fortran counts depend on thread timing and vary between runs.",
        }, new JsonSerializerOptions { WriteIndented = true }));
        Assert.Equal(0, serial.wrong);
        Assert.Equal(0, csharp.wrong);
    }
}
