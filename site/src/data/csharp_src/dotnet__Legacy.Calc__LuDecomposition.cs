namespace Legacy.Calc;

/// <summary>
/// Subroutines DECOMP (lines 292-431) and SOLVE (lines 432-478): Gaussian elimination with partial
/// pivoting and a condition estimate, from Forsythe, Malcolm and Moler, "Computer Methods for
/// Mathematical Computations" (Prentice-Hall, 1977).
/// </summary>
/// <remarks>
/// The Fortran factorises A in place and returns the pivots in IPVT, with IPVT(N) holding the
/// permutation sign. Here <see cref="Decompose"/> works on a copy and returns an object holding the
/// factors, the 0-based pivot rows, the sign and the condition estimate; <see cref="Solve"/> returns a
/// new vector. The arithmetic, including the order of every operation, is unchanged.
/// </remarks>
public sealed class LuDecomposition
{
    private readonly double[,] _lu;
    private readonly int[] _pivots;

    private LuDecomposition(double[,] lu, int[] pivots, int permutationSign, double condition)
    {
        _lu = lu;
        _pivots = pivots;
        PermutationSign = permutationSign;
        ConditionEstimate = condition;
    }

    /// <summary>Upper triangle U and the negated, permuted multipliers (the factorised A of the Fortran).</summary>
    public double[,] Factors => (double[,])_lu.Clone();

    /// <summary>IPVT(1..N-1) as 0-based row indices: the pivot row chosen at each elimination step.</summary>
    public int[] Pivots => (int[])_pivots.Clone();

    /// <summary>IPVT(N): (-1) to the number of row interchanges.</summary>
    public int PermutationSign { get; }

    /// <summary>COND: estimate of the 1-norm condition number; 1.0E32 when exact singularity was detected.</summary>
    public double ConditionEstimate { get; }

    /// <summary>DECOMP. The input matrix is not modified.</summary>
    public static LuDecomposition Decompose(double[,] matrix)
    {
        int n = matrix.GetLength(0);
        var a = (double[,])matrix.Clone();
        var pivots = new int[Math.Max(n - 1, 0)];
        int sign = 1;

        if (n == 1)
            return new LuDecomposition(a, pivots, sign, a[0, 0] != 0.0 ? 1.0 : ExactlySingular);

        // 1-norm of A (largest column sum of absolute values).
        double anorm = 0.0;
        for (int j = 0; j < n; j++)
        {
            double colSum = 0.0;
            for (int i = 0; i < n; i++)
                colSum = colSum + Math.Abs(a[i, j]);
            if (colSum > anorm)
                anorm = colSum;
        }

        // Gaussian elimination with partial pivoting.
        for (int k = 0; k < n - 1; k++)
        {
            int m = k;
            for (int i = k + 1; i < n; i++)
                if (Math.Abs(a[i, k]) > Math.Abs(a[m, k]))
                    m = i;
            pivots[k] = m;
            if (m != k)
                sign = -sign;
            double pivot = a[m, k];
            a[m, k] = a[k, k];
            a[k, k] = pivot;
            if (pivot == 0.0)
                continue; // skip the elimination step when the pivot is zero

            for (int i = k + 1; i < n; i++)
                a[i, k] = -a[i, k] / pivot; // multipliers

            for (int j = k + 1; j < n; j++)
            {
                double t = a[m, j];
                a[m, j] = a[k, j];
                a[k, j] = t;
                if (t == 0.0)
                    continue;
                for (int i = k + 1; i < n; i++)
                    a[i, j] = a[i, j] + a[i, k] * t;
            }
        }

        double condition = EstimateCondition(a, pivots, n, anorm);
        return new LuDecomposition(a, pivots, sign, condition);
    }

    /// <summary>
    /// COND = (1-norm of A) * (estimate of the 1-norm of A-inverse), by one step of inverse iteration:
    /// solve (A-transpose) y = e with e_k = +/-1 chosen for growth, then A z = y; estimate = |z|/|y|.
    /// </summary>
    private static double EstimateCondition(double[,] a, int[] pivots, int n, double anorm)
    {
        var work = new double[n];

        // Solve (A-transpose) * y = e.
        for (int k = 0; k < n; k++)
        {
            double t = 0.0;
            for (int i = 0; i < k; i++)
                t = t + a[i, k] * work[i];
            double ek = t < 0.0 ? -1.0 : 1.0;
            if (a[k, k] == 0.0)
                return ExactlySingular;
            work[k] = -(ek + t) / a[k, k];
        }

        for (int k = n - 2; k >= 0; k--)
        {
            double t = 0.0;
            for (int i = k + 1; i < n; i++)
                // LEGACY: line 400 reads WORK(K) where the analogous loop (line 390) uses WORK(I); it appears to be a misprint.
                // Reproduced as-is; it only affects COND, which the program never uses.
                t = t + a[i, k] * work[k];
            work[k] = t;
            int m = pivots[k];
            if (m != k)
                (work[m], work[k]) = (work[k], work[m]);
        }

        double ynorm = 0.0;
        for (int i = 0; i < n; i++)
            ynorm = ynorm + Math.Abs(work[i]);

        // Solve A * z = y.
        SolveInPlace(a, pivots, work);

        double znorm = 0.0;
        for (int i = 0; i < n; i++)
            znorm = znorm + Math.Abs(work[i]);

        double condition = anorm * znorm / ynorm;
        return condition < 1.0 ? 1.0 : condition;
    }

    /// <summary>SOLVE: returns x with A x = <paramref name="rightHandSide"/>.</summary>
    public double[] Solve(double[] rightHandSide)
    {
        var b = (double[])rightHandSide.Clone();
        SolveInPlace(_lu, _pivots, b);
        return b;
    }

    private static void SolveInPlace(double[,] a, int[] pivots, double[] b)
    {
        int n = b.Length;

        // Forward elimination.
        for (int k = 0; k < n - 1; k++)
        {
            int m = pivots[k];
            double t = b[m];
            b[m] = b[k];
            b[k] = t;
            for (int i = k + 1; i < n; i++)
                b[i] = b[i] + a[i, k] * t;
        }

        // Back substitution.
        for (int k = n - 1; k >= 1; k--)
        {
            b[k] = b[k] / a[k, k];
            double t = -b[k];
            for (int i = 0; i < k; i++)
                b[i] = b[i] + a[i, k] * t;
        }
        b[0] = b[0] / a[0, 0];
    }

    private const double ExactlySingular = 1.0e32;
}
