namespace Tca.Calc;

/// <summary>
/// Literal translations of FUNC, NONLIN, DECOMP and SOLVE (tca_program1.f lines 197-478).
/// Rulebook: same precision, same evaluation order, same maths calls, GOTOs mapped one by one.
/// </summary>
public static class Routines
{
    /// <summary>SUBROUTINE FUNC, lines 197-250: the five contact equations.</summary>
    public static void Func(TcaState st)
    {
        var x = st.B1.X; var y = st.B1.Y; var b = st.B2; var s = b.S;
        // 209-210
        double ef = -b.Const[0] * x[4] * x[4] / 2.0;
        double def = -b.Const[0] * x[4];
        double ct = Math.Cos(x[3]);                                   // 211
        double st4 = Math.Sin(x[3]);                                  // 213 (ST)
        double cfee = Math.Cos(x[2]);
        double sfee = Math.Sin(x[2]);
        double cfek = Math.Cos(x[2] + b.Rksi);
        double sfek = Math.Sin(x[2] + b.Rksi);
        double gf = Math.Acos((1.0 + def * b.Rmpg / (1.0 + b.Rmpg)) * b.Ck);   // 218
        double cfgk = Math.Cos(x[4] + gf - b.Rksi);
        double sfgk = Math.Sin(x[4] + gf - b.Rksi);
        double cfp = Math.Cos(x[4]);
        double sfp = Math.Sin(x[4]);
        double cfpg = Math.Cos(x[4] + gf);
        double sfpg = Math.Sin(x[4] + gf);
        double t3 = x[4] / b.Rmpg + ef + b.Rksi - gf;                 // 225
        double x11 = -(b.Rp + b.Rg) * sfp + b.Rg * sfgk + b.Rg * t3 * b.Ck * cfpg;   // 226
        double y11 = (b.Rp + b.Rg) * cfp - b.Rg * cfgk + b.Rg * t3 * b.Ck * sfpg;    // 227
        b.Xp = x11 * ct + b.R * (ct - 1.0);                           // 228
        b.Yp = y11;
        b.Zp = x11 * st4 + b.R * st4;                                 // 230
        double rnxp = cfpg * ct;
        double rnyp = sfpg;
        double rnzp = cfpg * st4;
        b.Xg = b.Rg * sfee + b.Rg * x[1] * b.Ck * cfek;               // 234
        b.Yg = -b.Rg * cfee + b.Rg * x[1] * b.Ck * sfek;              // 235
        double zg = x[0];
        double rnxg = cfek;
        double rnyg = sfek;
        double rnzg = 0.0;
        // 240-244 (S(I,J) -> s[I-1,J-1])
        y[0] = b.Cf * b.Xp + b.Sf * b.Yp - s[0, 0] * b.Xg - s[0, 1] * b.Yg - s[0, 2] * zg;
        y[1] = b.Cf * b.Yp - b.Sf * b.Xp - s[1, 0] * b.Xg - s[1, 1] * b.Yg - s[1, 2] * zg - b.C;
        y[2] = b.Zp - s[2, 0] * b.Xg - s[2, 1] * b.Yg - s[2, 2] * zg;
        y[3] = b.Cf * rnyp - b.Sf * rnxp - s[1, 0] * rnxg - s[1, 1] * rnyg - s[1, 2] * rnzg;
        y[4] = rnzp - s[2, 0] * rnxg - s[2, 1] * rnyg - s[2, 2] * rnzg;
        x[9] = Math.Sqrt(b.Xp * b.Xp + b.Yp * b.Yp);                  // 245
        x[10] = Math.Sqrt(b.Xg * b.Xg + b.Yg * b.Yg);                 // 246
    }

    /// <summary>SUBROUTINE NONLIN, lines 252-288: Newton-Raphson with backward-difference Jacobian.
    /// Returns silently after NC iterations without convergence, as the original does (open question 2).</summary>
    public static void Nonlin(TcaState st)
    {
        var b1 = st.B1; var x = b1.X; var y = b1.Y;
        int nc = b1.Nc, ne = b1.Ne;
        for (int i = 1; i <= nc; i++)                                 // DO 5
        {
            Func(st);                                                 // 261
            bool allSmall = true;
            for (int j = 1; j <= ne; j++)                             // DO 15
            {
                if (Math.Abs(y[j - 1]) > b1.Epsi) { allSmall = false; break; }   // 265 GO TO 25
            }
            if (allSmall) return;                                     // 267 GO TO 105
            for (int j = 1; j <= ne; j++) b1.Y1[j - 1] = y[j - 1];    // 25/35
            for (int j = 1; j <= ne; j++)                             // DO 45
            {
                double diff = Math.Abs(x[j - 1]) * b1.Delta;
                if (x[j - 1] == 0.0) diff = b1.Delta;
                double xmam = x[j - 1];
                x[j - 1] = x[j - 1] - diff;
                Func(st);
                x[j - 1] = xmam;
                for (int k = 1; k <= ne; k++) b1.A[k - 1, j - 1] = (b1.Y1[k - 1] - y[k - 1]) / diff;   // 55
            }
            for (int j = 1; j <= ne; j++) y[j - 1] = -b1.Y1[j - 1];  // 65
            double cond = 0.0;
            Decomp(b1.Ndim, ne, b1.A, ref cond, b1.Ipvt, b1.Work);    // 282
            Solve(b1.Ndim, ne, b1.A, y, b1.Ipvt);                     // 283
            for (int j = 1; j <= ne; j++) x[j - 1] = x[j - 1] + y[j - 1];   // 75
        }
    }

    /// <summary>SUBROUTINE DECOMP, lines 292-431 (Forsythe, Malcolm and Moler 1977), literal,
    /// including line 400 (WORK(K), see open question 1). A(I,J) is a[I-1,J-1]; ndim is the
    /// declared row dimension and is not needed for indexing a C# 2-D array.</summary>
    public static void Decomp(int ndim, int n, double[,] a, ref double cond, int[] ipvt, double[] work)
    {
        _ = ndim;
        double t;
        ipvt[n - 1] = 1;                                              // 335
        if (n == 1)                                                   // 336 GO TO 150
        {
            cond = 1.0;                                               // 150
            if (a[0, 0] != 0.0) return;
            cond = 1.0e32;                                            // 160
            return;
        }
        int nm1 = n - 1;
        double anorm = 0.0;
        for (int j = 1; j <= n; j++)                                  // DO 20
        {
            t = 0.0;
            for (int i = 1; i <= n; i++) t = t + Math.Abs(a[i - 1, j - 1]);
            if (t > anorm) anorm = t;
        }
        for (int k = 1; k <= nm1; k++)                                // DO 70
        {
            int kp1 = k + 1;
            int m = k;
            for (int i = kp1; i <= n; i++)                            // DO 30
                if (Math.Abs(a[i - 1, k - 1]) > Math.Abs(a[m - 1, k - 1])) m = i;
            ipvt[k - 1] = m;
            if (m != k) ipvt[n - 1] = -ipvt[n - 1];
            t = a[m - 1, k - 1];
            a[m - 1, k - 1] = a[k - 1, k - 1];
            a[k - 1, k - 1] = t;
            if (t == 0.0) continue;                                   // 361 GO TO 70
            for (int i = kp1; i <= n; i++) a[i - 1, k - 1] = -a[i - 1, k - 1] / t;   // 40
            for (int j = kp1; j <= n; j++)                            // DO 60
            {
                t = a[m - 1, j - 1];
                a[m - 1, j - 1] = a[k - 1, j - 1];
                a[k - 1, j - 1] = t;
                if (t == 0.0) continue;                               // 371 GO TO 60
                for (int i = kp1; i <= n; i++) a[i - 1, j - 1] = a[i - 1, j - 1] + a[i - 1, k - 1] * t;   // 50
            }
        }
        for (int k = 1; k <= n; k++)                                  // DO 100
        {
            t = 0.0;
            if (k != 1)                                               // 387 GO TO 90
            {
                int km1 = k - 1;
                for (int i = 1; i <= km1; i++) t = t + a[i - 1, k - 1] * work[i - 1];   // 80
            }
            double ek = 1.0;                                          // 90
            if (t < 0.0) ek = -1.0;
            if (a[k - 1, k - 1] == 0.0) { cond = 1.0e32; return; }    // 393 GO TO 160
            work[k - 1] = -(ek + t) / a[k - 1, k - 1];                // 100
        }
        for (int kb = 1; kb <= nm1; kb++)                             // DO 120
        {
            int k = n - kb;
            t = 0.0;
            int kp1 = k + 1;
            for (int i = kp1; i <= n; i++) t = t + a[i - 1, k - 1] * work[k - 1];   // 110: WORK(K) as in the listing
            work[k - 1] = t;
            int m = ipvt[k - 1];
            if (m == k) continue;                                     // 403 GO TO 120
            t = work[m - 1];
            work[m - 1] = work[k - 1];
            work[k - 1] = t;
        }
        double ynorm = 0.0;
        for (int i = 1; i <= n; i++) ynorm = ynorm + Math.Abs(work[i - 1]);
        Solve(ndim, n, a, work, ipvt);                                // 414
        double znorm = 0.0;
        for (int i = 1; i <= n; i++) znorm = znorm + Math.Abs(work[i - 1]);
        cond = anorm * znorm / ynorm;                                 // 421
        if (cond < 1.0) cond = 1.0;
    }

    /// <summary>SUBROUTINE SOLVE, lines 432-478.</summary>
    public static void Solve(int ndim, int n, double[,] a, double[] b, int[] ipvt)
    {
        _ = ndim;
        double t;
        if (n != 1)                                                   // 456 GO TO 50
        {
            int nm1 = n - 1;
            for (int k = 1; k <= nm1; k++)                            // DO 20
            {
                int kp1 = k + 1;
                int m = ipvt[k - 1];
                t = b[m - 1];
                b[m - 1] = b[k - 1];
                b[k - 1] = t;
                for (int i = kp1; i <= n; i++) b[i - 1] = b[i - 1] + a[i - 1, k - 1] * t;   // 10
            }
            for (int kb = 1; kb <= nm1; kb++)                         // DO 40
            {
                int km1 = n - kb;
                int k = km1 + 1;
                b[k - 1] = b[k - 1] / a[k - 1, k - 1];
                t = -b[k - 1];
                for (int i = 1; i <= km1; i++) b[i - 1] = b[i - 1] + a[i - 1, k - 1] * t;   // 30
            }
        }
        b[0] = b[0] / a[0, 0];                                        // 50
    }
}
