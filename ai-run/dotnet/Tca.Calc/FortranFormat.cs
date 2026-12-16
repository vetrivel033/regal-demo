using System.Numerics;
using System.Text;

namespace Tca.Calc;

/// <summary>gfortran Fw.d output editing (rulebook rule 12): exact binary value rounded
/// half-to-even, sign kept for negative values that round to zero, NaN/Infinity, asterisks on overflow.</summary>
public static class FortranFormat
{
    public static string F(double v, int w, int d)
    {
        if (double.IsNaN(v)) return w >= 3 ? "NaN".PadLeft(w) : new string('*', w);
        if (double.IsInfinity(v))
        {
            bool neg = v < 0;
            string s = neg ? (w >= 9 ? "-Infinity" : "-Inf") : (w >= 8 ? "Infinity" : "Inf");
            return s.Length <= w ? s.PadLeft(w) : new string('*', w);
        }
        bool negative = double.IsNegative(v);
        BigInteger q = ScaledRounded(Math.Abs(v), d);
        BigInteger pow = BigInteger.Pow(10, d);
        BigInteger ip = BigInteger.DivRem(q, pow, out BigInteger fp);
        string frac = d > 0 ? fp.ToString().PadLeft(d, '0') : "";
        string intPart = ip.ToString();
        var sb = new StringBuilder();
        if (negative) sb.Append('-');
        sb.Append(intPart).Append('.').Append(frac);
        string body = sb.ToString();
        if (body.Length > w && intPart == "0")
            body = (negative ? "-" : "") + "." + frac;               // drop optional leading zero
        return body.Length <= w ? body.PadLeft(w) : new string('*', w);
    }

    /// <summary>round(|v| * 10^d) exactly, ties to even.</summary>
    private static BigInteger ScaledRounded(double a, int d)
    {
        if (a == 0) return BigInteger.Zero;
        long bits = BitConverter.DoubleToInt64Bits(a);
        int exp = (int)((bits >> 52) & 0x7FF);
        long man = bits & 0xFFFFFFFFFFFFFL;
        if (exp == 0) exp = 1; else man |= 1L << 52;
        int e = exp - 1075;                                           // a = man * 2^e
        BigInteger num = new BigInteger(man) * BigInteger.Pow(10, d);
        if (e >= 0) return num << e;
        BigInteger den = BigInteger.One << -e;
        BigInteger qq = BigInteger.DivRem(num, den, out BigInteger r);
        int c = (r * 2).CompareTo(den);
        if (c > 0 || (c == 0 && !qq.IsEven)) qq += 1;
        return qq;
    }
}
