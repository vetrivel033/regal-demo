using System.Numerics;

namespace Legacy.Runner;

/// <summary>
/// Fortran Fw.d output editing, reproducing gfortran exactly: the value is rounded from its exact
/// binary value to d decimals, ties to even; a negative value keeps its minus sign even when it
/// rounds to zero ("-0.00"); the leading zero is dropped when that is the only way to fit ("-.50");
/// a value that does not fit is printed as w asterisks; NaN prints as "NaN", infinities as
/// "Infinity"/"-Infinity", or "Inf"/"-Inf" when the field is too narrow. Verified against gfortran for
/// over 12,000 values (Legacy.Calc.Tests/Fixtures/gfortran_fedit.txt).
/// </summary>
public static class FortranFormat
{
    public static string F(double value, int width, int decimals)
    {
        if (double.IsNaN(value))
            return Fit("NaN", width);
        if (double.IsInfinity(value))
        {
            string sign = value < 0 ? "-" : "";
            return width >= sign.Length + 8 ? Fit(sign + "Infinity", width) : Fit(sign + "Inf", width);
        }

        bool negative = double.IsNegative(value); // includes -0.0
        string digits = RoundedDigits(Math.Abs(value), decimals).PadLeft(decimals + 1, '0');
        string integerPart = digits[..^decimals];
        string fraction = digits[^decimals..];
        string text = (negative ? "-" : "") + integerPart + "." + fraction;
        if (text.Length > width && integerPart == "0")
            text = (negative ? "-" : "") + "." + fraction;
        return Fit(text, width);
    }

    private static string Fit(string text, int width) =>
        text.Length > width ? new string('*', width) : text.PadLeft(width);

    /// <summary>round(|value| * 10^decimals) as a digit string, computed exactly; ties go to even.</summary>
    private static string RoundedDigits(double magnitude, int decimals)
    {
        long bits = BitConverter.DoubleToInt64Bits(magnitude);
        int exponentBits = (int)((bits >> 52) & 0x7FF);
        long fractionBits = bits & 0xFFFFFFFFFFFFFL;
        BigInteger mantissa = exponentBits == 0 ? fractionBits : fractionBits | (1L << 52);
        int exponent = (exponentBits == 0 ? 1 : exponentBits) - 1075; // magnitude = mantissa * 2^exponent

        BigInteger scaled = mantissa * BigInteger.Pow(10, decimals);
        if (exponent >= 0)
            return (scaled << exponent).ToString();

        BigInteger denominator = BigInteger.One << -exponent;
        BigInteger quotient = BigInteger.DivRem(scaled, denominator, out BigInteger remainder);
        int half = (remainder * 2).CompareTo(denominator);
        if (half > 0 || (half == 0 && !quotient.IsEven))
            quotient += 1;
        return quotient.ToString();
    }
}
