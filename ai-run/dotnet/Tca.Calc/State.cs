namespace Tca.Calc;

/// <summary>COMMON /BLOCA1/ (tca_program1.f lines 25-26). Field order kept. Arrays are 0-based: X(i) is X[i-1].</summary>
public sealed class Bloca1
{
    public readonly double[] X = new double[11];
    public readonly double[] Y = new double[10];
    /// <summary>A(I,J) is A[I-1, J-1].</summary>
    public readonly double[,] A = new double[10, 10];
    public readonly double[] Y1 = new double[10];
    public readonly int[] Ipvt = new int[10];
    public readonly double[] Work = new double[10];
    public double Epsi, Delta;
    public int Nc, Ne, Ndim;
}

/// <summary>COMMON /BLOCA2/ (lines 27-28). Field order kept.</summary>
public sealed class Bloca2
{
    public double Alpha, Rksi, Rp, Rg, Rmpg, Rl, Sa, Ca, Dr, Ck, Sk, Hdc, C;
    /// <summary>S(I,J) is S[I-1, J-1].</summary>
    public readonly double[,] S = new double[3, 3];
    public double Sf, Cf, Sak, Cak, A1, Xp, Yp, Zp, Xg, Yg, R;
    public readonly double[] Const = new double[9];
}

/// <summary>Both COMMON blocks, passed explicitly instead of global state (rulebook rule 9).</summary>
public sealed class TcaState
{
    public readonly Bloca1 B1 = new();
    public readonly Bloca2 B2 = new();
}
