using System.Text.Json;
using Tca.Calc;

// Usage: dotnet Tca.Runner.dll <case.json>. Exit 0 report printed; 1 bad case file; 2 array overrun (legacy defect).
if (args.Length != 1) { Console.Error.WriteLine("usage: Tca.Runner <case.json>"); return 1; }
TcaInputs inp;
try
{
    using var doc = JsonDocument.Parse(File.ReadAllText(args[0]));
    var e = doc.RootElement.GetProperty("inputs");
    inp = new TcaInputs(
        e.GetProperty("pn").GetDouble(), e.GetProperty("n1").GetInt32(), e.GetProperty("rmpg").GetDouble(),
        e.GetProperty("pressure_angle_deg").GetDouble(), e.GetProperty("coe").GetDouble(), e.GetProperty("r").GetDouble(),
        e.GetProperty("const1").GetDouble(), e.GetProperty("nmis").GetInt32(), e.GetProperty("ng").GetInt32(),
        e.GetProperty("gammai_min").GetDouble(), e.GetProperty("feei_deg").GetDouble());
}
catch (Exception ex) { Console.Error.WriteLine($"bad case file: {ex.Message}"); return 1; }
try { Console.Out.Write(TcaProgram.Run(inp)); return 0; }
catch (ArrayOverrunException ex) { Console.Error.WriteLine(ex.Message); return 2; }
