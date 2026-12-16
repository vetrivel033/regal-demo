using System.Text;

namespace Tca.Calc;

/// <summary>Case inputs, in the units of the listing (lines 60-78).</summary>
public sealed record TcaInputs(
    double Pn, int N1, double Rmpg, double PressureAngleDeg, double Coe, double R,
    double Const1, int Nmis, int Ng, double GammaiMin, double FeeiDeg);

/// <summary>Raised where the original would write past a 99-element array (rulebook rule 11).</summary>
public sealed class ArrayOverrunException(string message) : Exception(message);

/// <summary>Main program, lines 23-195, translated literally. The Newton solver is passed in so the
/// same main logic can be driven by the C# NONLIN or by the original Fortran NONLIN (oracle check).</summary>
public static class TcaProgram
{
    /// <summary>One converged contact solve, at full precision, for the oracle comparison.</summary>
    public sealed record SolveTrace(int Ll, int L, int I, double[] X);

    public static string Run(TcaInputs inp, Action<TcaState>? nonlin = null, List<SolveTrace>? trace = null, TcaState? state = null)
    {
        nonlin ??= Routines.Nonlin;
        var st = state ?? new TcaState();
        var b1 = st.B1; var b2 = st.B2; var x = b1.X;
        var o = new StringBuilder();
        void Line(string s) => o.Append(s).Append('\n');

        var z = new double[99]; var err = new double[99]; var error = new double[99];
        b1.Nc = 100; b1.Delta = 1.0e-3; b1.Epsi = 1.0e-12;            // 45-47
        b1.Ndim = 10; b1.Ne = 5;                                      // 49-50
        b2.Dr = Math.Atan(1.0) / 45.0;                                // 51
        double dr = b2.Dr;
        double pn = inp.Pn; int n1 = inp.N1;                          // 60-66
        b2.Rmpg = inp.Rmpg;
        b2.Rksi = inp.PressureAngleDeg * dr;
        b2.Hdc = 1.0 / pn;
        double coe = inp.Coe;
        b2.R = inp.R;
        b2.Const[0] = inp.Const1;                                     // 70
        int nmis = inp.Nmis, ng = inp.Ng;
        double gammai = inp.GammaiMin;
        double feei = inp.FeeiDeg * dr;                               // 78

        b2.Rp = (double)((float)n1 / 2.0f) / pn;                      // 88: FLOAT(N1)/2. is single precision
        b2.Rg = b2.Rp * b2.Rmpg;
        b2.C = (b2.Rp + b2.Rg) * coe;
        b2.Ck = Math.Cos(b2.Rksi);
        b2.Sk = Math.Sin(b2.Rksi);
        int ncoef = (int)(360.0 * dr / feei / (double)(float)n1 + 0.3);   // 93: truncation
        int n = ncoef * 2 + 1;
        int nt = n - ncoef;
        double fii = 360.0 / b2.Rmpg / (double)(float)n1;             // 96
        if (n > 99) throw new ArrayOverrunException(
            $"N={n} pinion angles would be written into 99-element arrays (Z, ERR, ERROR; line 24). The original program writes past the end; this case is a legacy defect.");

        var s = b2.S;
        for (int i = 1; i <= 3; i++)                                  // DO 5
            for (int j = 1; j <= 3; j++) { s[i - 1, j - 1] = 0.0; if (i == j) s[i - 1, j - 1] = 1.0; }

        double atemp1 = 0.0;                                          // read only after being set (rulebook rule 10)
        for (int ll = 1; ll <= ng; ll++)                              // DO 15
        {
            double gamma = gammai * (double)(float)(ll - 1) / 60.0 * dr;   // 104
            double cg = Math.Cos(gamma), sg = Math.Sin(gamma);
            gamma = gamma / dr * 60.0;
            Line("1"); Line(""); Line("");
            if (nmis == 1)
            {
                Line(" C=" + FortranFormat.F(coe, 4, 2) + "*(RP+RG);" + "             CROSSING ANGLE=" + FortranFormat.F(gamma, 5, 1) + " (M)");
                s[0, 0] = cg; s[0, 2] = -sg; s[2, 0] = sg; s[2, 2] = cg;
            }
            else
            {
                Line(" C=" + FortranFormat.F(coe, 4, 2) + "*(RP+RG);" + "             INTERSECTING ANGLE=" + FortranFormat.F(gamma, 5, 1) + " (M)");
                s[1, 1] = cg; s[1, 2] = -sg; s[2, 1] = sg; s[2, 2] = cg;
            }
            double xin = 0.0;
            for (int l = 1; l <= 2; l++)                              // DO 25
            {
                for (int i = 1; i <= 4; i++) x[i - 1] = 0.0;          // DO 35
                bool firstPassDone = false;
                for (int i = 1; i <= n; i++)                          // DO 45
                {
                    x[6] = feei * (double)(float)(i - (n + 1) / 2);   // 131
                    if (l == 1) x[6] = 0.0;
                    x[4] = Math.Asin(b2.Rp * x[6] * b2.Sk / b2.R);   // 133
                    x[1] = x[6] / b2.Rmpg;
                    b2.Sf = Math.Sin(x[6]);
                    b2.Cf = Math.Cos(x[6]);
                    nonlin(st);                                       // 137
                    trace?.Add(new SolveTrace(ll, l, i, (double[])x.Clone()));
                    x[7] = x[1] + x[2];
                    if (l == 1)
                    {
                        xin = x[7];
                        Line(""); Line(""); Line(""); Line("");
                        Line("        FEE1(D)        FEE2(D)        K-ERROR(S)     RP             RG");
                        Line("");
                        firstPassDone = true;
                        break;                                        // 144 GO TO 25
                    }
                    x[7] = x[7] - xin;
                    x[6] = x[6] / dr;
                    x[7] = x[7] / dr;
                    x[8] = (x[7] - x[6] / b2.Rmpg) * 3600.0;          // 149
                    z[i - 1] = x[7];
                    err[i - 1] = x[8];
                    var row = new StringBuilder(" ");
                    for (int j = 7; j <= 11; j++) row.Append(FortranFormat.F(x[j - 1], 15, 7));
                    Line(row.ToString());                             // 152
                }
                if (firstPassDone) continue;                          // GO TO 25

                Line(""); Line(""); Line(" FIND THE WORKING RANGE FOR ONE TOOTH:"); Line("");   // 155
                for (int i = 1; i <= nt; i++)                         // DO 55
                {
                    x[6] = feei * (double)(float)(i - (n + 1) / 2) / dr / 2.0;   // 158
                    x[7] = x[6] + fii;
                    int kk0 = i + ncoef;
                    double angle = z[kk0 - 1] - z[i - 1];
                    error[i - 1] = (angle - fii) * 3600.0;
                    Line(" (" + FortranFormat.F(x[6], 7, 2) + "----" + FortranFormat.F(x[7], 7, 2) + "):" + FortranFormat.F(angle, 15, 7));
                }
                int iFound = 0;
                for (int i = 1; i <= nt; i++)                         // DO 65
                {
                    double atemp2 = error[i - 1];
                    if (i != 1 && atemp1 > 0.0 && atemp2 <= 0.0) { iFound = i; break; }   // 169 GOTO 75
                    atemp1 = atemp2;
                }
                if (iFound == 0)
                {
                    Line(""); Line(""); Line(" MESHING IS DISCONTINOUS");   // 173
                    continue;                                         // 175 GOTO 25
                }
                int ii = iFound;                                      // 75
                double atemp2f = error[ii - 1];
                if (Math.Abs(atemp1) < Math.Abs(atemp2f)) ii = ii - 1;
                double emax = 0.0, emin = 0.0;
                for (int j = 1; j <= ncoef; j++)                      // DO 85
                {
                    int ks = ii + j - 1;
                    double et0 = err[ks - 1];
                    if (et0 < emin) emin = et0;
                    if (et0 > emax) emax = et0;
                }
                double et = emax - emin;
                int kk = ii + ncoef;
                Line(""); Line("");
                Line(" WORKING RANGE FOR THE GEAR TOOTH: " + FortranFormat.F(z[ii - 1], 7, 2) + "----" + FortranFormat.F(z[kk - 1], 7, 2));
                Line(" THE MAXIMUM KINEMATIC ERROR: " + FortranFormat.F(et, 15, 7) + " (S)");
            }
        }
        Line("1");                                                    // 192
        return o.ToString();
    }
}
