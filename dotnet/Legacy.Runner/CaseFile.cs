using System.Text.Json;
using Legacy.Calc;

namespace Legacy.Runner;

/// <summary>
/// Reads a case file (cases/*.json): {"id": ..., "inputs": {"pn": ..., ...}}. An input that is
/// absent keeps the listing value, as in pipeline/run_fortran.py; an unknown input is an error.
/// </summary>
public static class CaseFile
{
    public static GearPairInputs Load(string path) => Parse(File.ReadAllText(path));

    public static GearPairInputs Parse(string json)
    {
        using var doc = JsonDocument.Parse(json);
        if (!doc.RootElement.TryGetProperty("inputs", out var inputs) || inputs.ValueKind != JsonValueKind.Object)
            throw new InvalidDataException("case file has no \"inputs\" object");

        var r = GearPairInputs.ListingDefaults;
        foreach (var p in inputs.EnumerateObject())
        {
            r = p.Name switch
            {
                "pn" => r with { DiametralPitch = p.Value.GetDouble() },
                "n1" => r with { PinionTeeth = Integer(p.Value) },
                "rmpg" => r with { GearRatio = p.Value.GetDouble() },
                "pressure_angle_deg" => r with { PressureAngleDeg = p.Value.GetDouble() },
                "coe" => r with { CenterDistanceCoefficient = p.Value.GetDouble() },
                "r" => r with { GeneratingRadius = p.Value.GetDouble() },
                "const1" => r with { CrowningConstant = p.Value.GetDouble() },
                "nmis" => r with { MisalignmentType = Integer(p.Value) },
                "ng" => r with { MisalignmentCount = Integer(p.Value) },
                "gammai_min" => r with { MisalignmentStepArcmin = p.Value.GetDouble() },
                "feei_deg" => r with { PinionStepDeg = p.Value.GetDouble() },
                _ => throw new InvalidDataException($"unknown input '{p.Name}'"),
            };
        }
        return r;
    }

    /// <summary>Integer inputs are truncated as Python's int() does in pipeline/run_fortran.py.</summary>
    private static int Integer(JsonElement e) => (int)Math.Truncate(e.GetDouble());
}
