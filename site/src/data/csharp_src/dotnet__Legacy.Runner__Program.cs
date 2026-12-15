using System.Runtime.InteropServices;
using Legacy.Calc;
using Legacy.Runner;

// Legacy.Runner <case.json>
//   Runs the converted Program I on one case file and prints the same report the Fortran prints.
// Legacy.Runner --version
//   Prints the .NET runtime description.
// Exit codes: 0 = report printed; 1 = bad arguments or case file; 2 = inputs exceed the legacy limits.

if (args is ["--version"])
{
    Console.Out.Write(RuntimeInformation.FrameworkDescription + "\n");
    return 0;
}
if (args.Length != 1)
{
    Console.Error.WriteLine("usage: Legacy.Runner <case.json> | --version");
    return 1;
}

GearPairInputs inputs;
try
{
    inputs = CaseFile.Load(args[0]);
}
catch (Exception e) when (e is IOException or InvalidDataException or System.Text.Json.JsonException or InvalidOperationException or FormatException)
{
    Console.Error.WriteLine($"ERROR: cannot read case file '{args[0]}': {e.Message}");
    return 1;
}

try
{
    var result = new KinematicErrorCalculator().Calculate(inputs);
    Console.Out.Write(FortranReport.Render(result));
    return 0;
}
catch (TableCapacityExceededException e)
{
    Console.Error.WriteLine($"ERROR: {e.Message}");
    return 2;
}
