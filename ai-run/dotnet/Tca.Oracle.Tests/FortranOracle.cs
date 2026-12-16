using System.Runtime.InteropServices;
using Tca.Calc;

namespace Tca.Oracle.Tests;

/// <summary>The original Fortran routines (lines 196-478, copied verbatim) built as libtca.so with
/// gfortran -std=legacy -O0, called directly from C#. COMMON blocks are read and written in place.
/// Set TCA_ORACLE_LIB to use another build (e.g. the --coverage one).</summary>
public static unsafe class FortranOracle
{
    static readonly IntPtr Lib = NativeLibrary.Load(Environment.GetEnvironmentVariable("TCA_ORACLE_LIB")
        ?? Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../../oracle/libtca.so")));
    static readonly byte* B1 = (byte*)NativeLibrary.GetExport(Lib, "bloca1_");
    static readonly byte* B2 = (byte*)NativeLibrary.GetExport(Lib, "bloca2_");
    static readonly delegate* unmanaged<void> FuncP = (delegate* unmanaged<void>)NativeLibrary.GetExport(Lib, "func_");
    static readonly delegate* unmanaged<void> NonlinP = (delegate* unmanaged<void>)NativeLibrary.GetExport(Lib, "nonlin_");
    static readonly delegate* unmanaged<int*, int*, double*, double*, int*, double*, void> DecompP =
        (delegate* unmanaged<int*, int*, double*, double*, int*, double*, void>)NativeLibrary.GetExport(Lib, "decomp_");
    static readonly delegate* unmanaged<int*, int*, double*, double*, int*, void> SolveP =
        (delegate* unmanaged<int*, int*, double*, double*, int*, void>)NativeLibrary.GetExport(Lib, "solve_");

    // Byte offsets inside the COMMON blocks (sequence association, no padding needed).
    const int X = 0, Y = 88, A = 168, Y1 = 968, IPVT = 1048, WORK = 1088, EPSI = 1168, DELTA = 1176, NC = 1184, NE = 1188, NDIM = 1192;
    static double* D(byte* p, int off) => (double*)(p + off);
    static int* I(byte* p, int off) => (int*)(p + off);

    public static void Push(TcaState s)
    {
        var b1 = s.B1; var b2 = s.B2;
        for (int i = 0; i < 11; i++) D(B1, X)[i] = b1.X[i];
        for (int i = 0; i < 10; i++) { D(B1, Y)[i] = b1.Y[i]; D(B1, Y1)[i] = b1.Y1[i]; D(B1, WORK)[i] = b1.Work[i]; I(B1, IPVT)[i] = b1.Ipvt[i]; }
        for (int i = 0; i < 10; i++) for (int j = 0; j < 10; j++) D(B1, A)[j * 10 + i] = b1.A[i, j];   // column-major
        *D(B1, EPSI) = b1.Epsi; *D(B1, DELTA) = b1.Delta; *I(B1, NC) = b1.Nc; *I(B1, NE) = b1.Ne; *I(B1, NDIM) = b1.Ndim;
        double* p = (double*)B2;
        double[] head = { b2.Alpha, b2.Rksi, b2.Rp, b2.Rg, b2.Rmpg, b2.Rl, b2.Sa, b2.Ca, b2.Dr, b2.Ck, b2.Sk, b2.Hdc, b2.C };
        for (int i = 0; i < 13; i++) p[i] = head[i];
        for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) p[13 + j * 3 + i] = b2.S[i, j];
        double[] mid = { b2.Sf, b2.Cf, b2.Sak, b2.Cak, b2.A1, b2.Xp, b2.Yp, b2.Zp, b2.Xg, b2.Yg, b2.R };
        for (int i = 0; i < 11; i++) p[22 + i] = mid[i];
        for (int i = 0; i < 9; i++) p[33 + i] = b2.Const[i];
    }

    public static void Pull(TcaState s)
    {
        var b1 = s.B1; var b2 = s.B2;
        for (int i = 0; i < 11; i++) b1.X[i] = D(B1, X)[i];
        for (int i = 0; i < 10; i++) { b1.Y[i] = D(B1, Y)[i]; b1.Y1[i] = D(B1, Y1)[i]; b1.Work[i] = D(B1, WORK)[i]; b1.Ipvt[i] = I(B1, IPVT)[i]; }
        for (int i = 0; i < 10; i++) for (int j = 0; j < 10; j++) b1.A[i, j] = D(B1, A)[j * 10 + i];
        double* p = (double*)B2;
        b2.Xp = p[27]; b2.Yp = p[28]; b2.Zp = p[29]; b2.Xg = p[30]; b2.Yg = p[31];
    }

    public static void Func(TcaState s) { Push(s); FuncP(); Pull(s); }
    public static void Nonlin(TcaState s) { Push(s); NonlinP(); Pull(s); }

    public static double Decomp(int ndim, int n, double[,] a, int[] ipvt, double[] work)
    {
        var fa = new double[ndim * n];
        for (int i = 0; i < ndim; i++) for (int j = 0; j < n; j++) fa[j * ndim + i] = a[i, j];
        double cond = 0;
        fixed (double* pa = fa, pw = work) fixed (int* pi = ipvt) DecompP(&ndim, &n, pa, &cond, pi, pw);
        for (int i = 0; i < ndim; i++) for (int j = 0; j < n; j++) a[i, j] = fa[j * ndim + i];
        return cond;
    }

    public static void Solve(int ndim, int n, double[,] a, double[] b, int[] ipvt)
    {
        var fa = new double[ndim * n];
        for (int i = 0; i < ndim; i++) for (int j = 0; j < n; j++) fa[j * ndim + i] = a[i, j];
        fixed (double* pa = fa, pb = b) fixed (int* pi = ipvt) SolveP(&ndim, &n, pa, pb, pi);
    }
}
