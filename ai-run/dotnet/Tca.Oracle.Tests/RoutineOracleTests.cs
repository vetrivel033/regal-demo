using System.Text.Json;
using Tca.Calc;

namespace Tca.Oracle.Tests;

/// <summary>Routine-level differential checks: C# against the live Fortran, bit for bit (rulebook rule 13).</summary>
public class RoutineOracleTests
{
    static readonly string OutDir = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../../out"));

    static bool Same(double a, double b) =>
        (double.IsNaN(a) && double.IsNaN(b)) || BitConverter.DoubleToInt64Bits(a) == BitConverter.DoubleToInt64Bits(b);

    static void Record(string name, object result)
    {
        Directory.CreateDirectory(OutDir);
        File.WriteAllText(Path.Combine(OutDir, $"oracle_{name}.json"), JsonSerializer.Serialize(result, new JsonSerializerOptions { WriteIndented = true }));
    }

    /// <summary>A random but program-shaped state: gear data as in the listing's input block, misalignment
    /// matrix as lines 98-124, unknowns near a contact solution. One trial in ten uses wild values.</summary>
    internal static TcaState RandomState(Random r)
    {
        var s = new TcaState(); var b1 = s.B1; var b2 = s.B2;
        bool wild = r.NextDouble() < 0.1;
        b1.Nc = 100; b1.Delta = 1e-3; b1.Epsi = 1e-12; b1.Ndim = 10; b1.Ne = 5;
        b2.Dr = Math.Atan(1.0) / 45.0;
        double pn = 2 + r.NextDouble() * 18; int n1 = r.Next(8, 61);
        b2.Rmpg = 1 + r.NextDouble() * 4; b2.Rksi = (10 + r.NextDouble() * 20) * b2.Dr;
        b2.Rp = n1 / 2.0 / pn; b2.Rg = b2.Rp * b2.Rmpg; b2.C = (b2.Rp + b2.Rg) * (0.95 + r.NextDouble() * 0.1);
        b2.Ck = Math.Cos(b2.Rksi); b2.Sk = Math.Sin(b2.Rksi); b2.R = 20 + r.NextDouble() * 1000;
        b2.Const[0] = r.NextDouble() * 2e-3 * (wild ? 5000 : 1);
        double g = r.NextDouble() * 60 / 60 * b2.Dr, cg = Math.Cos(g), sg = Math.Sin(g);
        for (int i = 0; i < 3; i++) b2.S[i, i] = 1;
        if (r.Next(2) == 0) { b2.S[0, 0] = cg; b2.S[0, 2] = -sg; b2.S[2, 0] = sg; b2.S[2, 2] = cg; }
        else { b2.S[1, 1] = cg; b2.S[1, 2] = -sg; b2.S[2, 1] = sg; b2.S[2, 2] = cg; }
        double fee1 = (r.NextDouble() * 40 - 20) * b2.Dr;
        b2.Sf = Math.Sin(fee1); b2.Cf = Math.Cos(fee1);
        double scale = wild ? 50 : 0.05;
        for (int i = 0; i < 5; i++) b1.X[i] = (r.NextDouble() * 2 - 1) * scale;
        if (r.Next(4) == 0) b1.X[r.Next(5)] = 0.0;                    // exercises DIFF=DELTA branch (line 272)
        b1.X[1] += fee1 / b2.Rmpg; b1.X[4] = Math.Asin(Math.Clamp(b2.Rp * fee1 * b2.Sk / b2.R, -1, 1));
        return s;
    }

    static TcaState Clone(TcaState a)
    {
        var s = new TcaState();
        Array.Copy(a.B1.X, s.B1.X, 11); Array.Copy(a.B1.Y, s.B1.Y, 10);
        Array.Copy(a.B1.A, s.B1.A, 100); Array.Copy(a.B1.Ipvt, s.B1.Ipvt, 10); Array.Copy(a.B1.Work, s.B1.Work, 10);
        s.B1.Epsi = a.B1.Epsi; s.B1.Delta = a.B1.Delta; s.B1.Nc = a.B1.Nc; s.B1.Ne = a.B1.Ne; s.B1.Ndim = a.B1.Ndim;
        var p = a.B2; var q = s.B2;
        (q.Rksi, q.Rp, q.Rg, q.Rmpg, q.Dr, q.Ck, q.Sk, q.C, q.Sf, q.Cf, q.R) = (p.Rksi, p.Rp, p.Rg, p.Rmpg, p.Dr, p.Ck, p.Sk, p.C, p.Sf, p.Cf, p.R);
        Array.Copy(p.S, q.S, 9); Array.Copy(p.Const, q.Const, 9);
        return s;
    }

    static List<string> CompareState(TcaState f, TcaState c)
    {
        var bad = new List<string>();
        for (int i = 0; i < 11; i++) if (!Same(f.B1.X[i], c.B1.X[i])) bad.Add($"X({i + 1})");
        for (int i = 0; i < 5; i++) if (!Same(f.B1.Y[i], c.B1.Y[i])) bad.Add($"Y({i + 1})");
        foreach (var (n, a, b) in new[] { ("XP", f.B2.Xp, c.B2.Xp), ("YP", f.B2.Yp, c.B2.Yp), ("ZP", f.B2.Zp, c.B2.Zp), ("XG", f.B2.Xg, c.B2.Xg), ("YG", f.B2.Yg, c.B2.Yg) })
            if (!Same(a, b)) bad.Add(n);
        return bad;
    }

    [Fact]
    public void Func_matches_Fortran_bit_for_bit()
    {
        var r = new Random(1); int trials = 20000, nanTrials = 0; var fails = new List<string>();
        for (int t = 0; t < trials; t++)
        {
            var c = RandomState(r); var f = Clone(c);
            Routines.Func(c); FortranOracle.Func(f);
            if (double.IsNaN(c.B1.Y[0])) nanTrials++;
            var bad = CompareState(f, c);
            if (bad.Count > 0 && fails.Count < 20) fails.Add($"trial {t}: {string.Join(",", bad)}");
        }
        Record("func", new { routine = "FUNC", trials, nan_trials = nanTrials, mismatching_trials = fails.Count, examples = fails, rule = "bit-exact, NaN==NaN" });
        Assert.Empty(fails);
    }

    [Fact]
    public void Nonlin_matches_Fortran_bit_for_bit()
    {
        var r = new Random(2); int trials = 5000; var fails = new List<string>(); int converged = 0;
        for (int t = 0; t < trials; t++)
        {
            var c = RandomState(r); var f = Clone(c);
            Routines.Nonlin(c); FortranOracle.Nonlin(f);
            if (c.B1.Y.Take(5).All(v => Math.Abs(v) <= 1e-12)) converged++;
            var bad = CompareState(f, c);
            for (int i = 0; i < 5; i++) for (int j = 0; j < 5; j++) if (!Same(f.B1.A[i, j], c.B1.A[i, j])) { bad.Add($"A({i + 1},{j + 1})"); }
            if (bad.Count > 0 && fails.Count < 20) fails.Add($"trial {t}: {string.Join(",", bad.Take(8))}");
        }
        Record("nonlin", new { routine = "NONLIN", trials, converged_trials = converged, not_converged_trials = trials - converged, mismatching_trials = fails.Count, examples = fails, rule = "bit-exact on X, Y, A, contact points" });
        Assert.Empty(fails);
    }

    static double[,] RandomMatrix(Random r, int n, int kind)
    {
        var a = new double[10, 10];
        for (int i = 0; i < n; i++) for (int j = 0; j < n; j++)
            a[i, j] = kind switch { 1 => r.Next(-2, 3), _ => r.NextDouble() * 2 - 1 };     // kind 1: small integers, exact zero pivots likely
        if (kind == 2 && n > 1) { int j = r.Next(n); for (int i = 0; i < n; i++) a[i, j] = 0; }   // zero column: singular
        if (kind == 3 && n > 1) { int i0 = r.Next(n), i1 = (i0 + 1) % n; for (int j = 0; j < n; j++) a[i1, j] = a[i0, j]; }   // repeated row
        if (kind == 4) for (int i = 0; i < n; i++) for (int j = 0; j < n; j++) a[i, j] = 0;
        return a;
    }

    [Fact]
    public void Decomp_and_Solve_match_Fortran_bit_for_bit()
    {
        var r = new Random(3); int trials = 20000; var fails = new List<string>(); var kinds = new int[5]; int singular = 0;
        for (int t = 0; t < trials; t++)
        {
            int n = r.Next(1, 11), kind = r.Next(5); kinds[kind]++;
            var ac = RandomMatrix(r, n, kind); var af = (double[,])ac.Clone();
            int[] pc = new int[10], pf = new int[10]; double[] wc = new double[10], wf = new double[10];
            double condC = 0; Routines.Decomp(10, n, ac, ref condC, pc, wc);
            double condF = FortranOracle.Decomp(10, n, af, pf, wf);
            var bad = new List<string>();
            if (!Same(condC, condF)) bad.Add("COND");
            for (int i = 0; i < 10; i++) for (int j = 0; j < n; j++) if (!Same(ac[i, j], af[i, j])) bad.Add($"A({i + 1},{j + 1})");
            for (int i = 0; i < n; i++) { if (pc[i] != pf[i]) bad.Add($"IPVT({i + 1})"); if (!Same(wc[i], wf[i])) bad.Add($"WORK({i + 1})"); }
            if (condC < 1e32)
            {
                var bc = new double[10]; for (int i = 0; i < n; i++) bc[i] = r.NextDouble() * 2 - 1; var bf = (double[])bc.Clone();
                Routines.Solve(10, n, ac, bc, pc); FortranOracle.Solve(10, n, af, bf, pf);
                for (int i = 0; i < n; i++) if (!Same(bc[i], bf[i])) bad.Add($"B({i + 1})");
            }
            else singular++;
            if (bad.Count > 0 && fails.Count < 20) fails.Add($"trial {t} n={n} kind={kind}: {string.Join(",", bad.Take(8))}");
        }
        Record("decomp_solve", new { routine = "DECOMP+SOLVE", trials, by_kind = new { random = kinds[0], small_integer = kinds[1], zero_column = kinds[2], repeated_row = kinds[3], all_zero = kinds[4] }, flagged_singular = singular, mismatching_trials = fails.Count, examples = fails, rule = "bit-exact on A, IPVT, WORK, COND, solution" });
        Assert.Empty(fails);
    }
}
