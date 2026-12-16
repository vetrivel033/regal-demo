"""Plant known bugs in the C# conversion, one at a time, and record which checks catch them.

Each mutation is applied to a copy of Routines.cs, the oracle tests are run, and the file is restored.
Writes ai-run/out/mutations.json. Run from the repo root: python3 ai-run/mutation_check.py
"""
import json
import re
import subprocess
from pathlib import Path

AI = Path(__file__).resolve().parent
SRC = AI / "dotnet" / "Tca.Calc" / "Routines.cs"
TESTS = AI / "dotnet" / "Tca.Oracle.Tests"

MUTATIONS = [
    {"id": "decomp_line400_textbook",
     "description": "\"Fix\" DECOMP line 400 to the textbook WORK(I), as a reviewer might",
     "find": "t = t + a[i - 1, k - 1] * work[k - 1];   // 110",
     "replace": "t = t + a[i - 1, k - 1] * work[i - 1];   // 110"},
    {"id": "func_line226_reorder",
     "description": "Rewrite -(RP+RG)*SFP as -RP*SFP - RG*SFP in FUNC line 226 (same algebra, different rounding)",
     "find": "double x11 = -(b.Rp + b.Rg) * sfp",
     "replace": "double x11 = -b.Rp * sfp - b.Rg * sfp"},
    {"id": "nonlin_line274_forward_difference",
     "description": "Forward instead of backward difference for the Jacobian in NONLIN line 274",
     "find": "x[j - 1] = x[j - 1] - diff;",
     "replace": "x[j - 1] = x[j - 1] + diff;"},
]


def run_tests():
    p = subprocess.run(["dotnet", "test", str(TESTS), "--logger", "console;verbosity=normal"],
                       capture_output=True, text=True, timeout=900)
    failed = sorted(set(re.findall(r"Failed (Tca\.Oracle\.Tests\.[\w.]+)", p.stdout)))
    return p.returncode, [f.split(".")[-1] for f in failed]


def printed_report_check():
    """Rebuild the runner and count cases whose printed report is still identical to the Fortran's."""
    subprocess.run(["dotnet", "build", str(AI / "dotnet" / "Tca.Runner"), "-c", "Release", "-v", "q"], capture_output=True, check=True)
    subprocess.run(["python3", str(AI / "whole_program.py")], capture_output=True, check=True)
    s = json.loads((AI / "out" / "whole_program.json").read_text())["summary"]
    return {"cases": s["cases"], "report_text_identical": s["report_text_identical"]}


def main():
    original = SRC.read_text()
    results = []
    try:
        for m in MUTATIONS:
            assert original.count(m["find"]) == 1, f"mutation anchor not unique: {m['id']}"
            SRC.write_text(original.replace(m["find"], m["replace"]))
            code, failed = run_tests()
            printed = printed_report_check()
            results.append({"id": m["id"], "description": m["description"], "caught": code != 0 and bool(failed),
                            "failing_checks": failed, "printed_report_check": printed})
            print(m["id"], "caught" if failed else "MISSED", failed)
    finally:
        SRC.write_text(original)
    code, failed = run_tests()
    clean_printed = printed_report_check()
    out = {"mutations": results, "caught": sum(r["caught"] for r in results), "planted": len(results),
           "clean_run_passes": code == 0 and not failed, "clean_printed_report_check": clean_printed}
    (AI / "out" / "mutations.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "mutations"}))


if __name__ == "__main__":
    main()
