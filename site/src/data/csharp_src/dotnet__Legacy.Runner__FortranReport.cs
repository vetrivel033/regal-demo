using System.Text;
using Legacy.Calc;
using static Legacy.Runner.FortranFormat;

namespace Legacy.Runner;

/// <summary>
/// Prints a <see cref="KinematicErrorResult"/> as the text the Fortran program writes to unit 6,
/// character for character. Each method reproduces one FORMAT statement of tca_program1.f;
/// a "/" in a FORMAT ends a line, and "1H1" is the carriage-control character '1' that gfortran
/// prints literally.
/// </summary>
public static class FortranReport
{
    public static string Render(KinematicErrorResult result)
    {
        var o = new StringBuilder();
        foreach (var block in result.Misalignments)
        {
            BlockHeader(o, result.CenterDistanceCoefficient, block);
            if (block.ReferencePassSkipped)
                RangeSection(o, block);   // first pass of DO 25 never reached the table (N < 1)
            else
                MeshTable(o, block);
            RangeSection(o, block);
        }
        o.Append("1\n");                   // FORMAT 90: (1H1)
        return o.ToString();
    }

    /// <summary>FORMAT 10 (crossed axes) / FORMAT 20 (intersecting axes).</summary>
    private static void BlockHeader(StringBuilder o, double coe, MisalignmentResult block)
    {
        string kind = block.CrossedAxes ? "CROSSING" : "INTERSECTING";
        o.Append("1\n\n\n");
        o.Append(" C=").Append(F(coe, 4, 2)).Append("*(RP+RG);")
         .Append("             ").Append(kind).Append(" ANGLE=").Append(F(block.MisalignmentArcmin, 5, 1)).Append(" (M)\n");
    }

    /// <summary>FORMAT 30 (column headings) and FORMAT 40 (one line per pinion position).</summary>
    private static void MeshTable(StringBuilder o, MisalignmentResult block)
    {
        o.Append("\n\n\n\n");
        o.Append("        FEE1(D)        FEE2(D)        K-ERROR(S)     RP             RG\n\n");
        foreach (var row in block.MeshTable)
        {
            o.Append(' ')
             .Append(F(row.PinionAngleDeg, 15, 7))
             .Append(F(row.GearAngleDeg, 15, 7))
             .Append(F(row.KinematicErrorArcsec, 15, 7))
             .Append(F(row.PinionContactRadius, 15, 7))
             .Append(F(row.GearContactRadius, 15, 7))
             .Append('\n');
        }
    }

    /// <summary>FORMAT 50, FORMAT 60 per candidate range, then FORMAT 80 or FORMAT 70.</summary>
    private static void RangeSection(StringBuilder o, MisalignmentResult block)
    {
        o.Append("\n\n FIND THE WORKING RANGE FOR ONE TOOTH:\n\n");
        foreach (var row in block.RangeSearch)
            o.Append(" (").Append(F(row.StartDeg, 7, 2)).Append("----").Append(F(row.EndDeg, 7, 2)).Append("):")
             .Append(F(row.GearRotationDeg, 15, 7)).Append('\n');

        if (block.WorkingRange is { } range)
        {
            o.Append("\n\n WORKING RANGE FOR THE GEAR TOOTH: ")
             .Append(F(range.StartDeg, 7, 2)).Append("----").Append(F(range.EndDeg, 7, 2)).Append('\n')
             .Append(" THE MAXIMUM KINEMATIC ERROR: ").Append(F(range.MaxKinematicErrorArcsec, 15, 7)).Append(" (S)\n");
        }
        else
        {
            o.Append("\n\n MESHING IS DISCONTINOUS\n");
        }
    }
}
