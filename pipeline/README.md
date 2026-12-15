# Pipeline: Fortran baseline runner

`python3 -m pipeline.run_fortran [case.json ...]` runs every file in `cases/` (or the given ones) and writes `out/fortran/<case_id>.json`. Tests: `python3 -m pytest tests -v`. Shared paths live in `pipeline/paths.py`.

## How inputs reach the program
`source/original/tca_program1.f` has no READ; its inputs are assignments (lines 55-80). `run_case` copies the source to `build/cases/<id>/`, replaces only the assignment lines whose value differs from the listing, compiles with `gfortran -std=legacy -O0` and runs it. Each replacement is recorded in `substitutions` (`line`, `original`, `replaced`). NDBUG is left at the listing value (2).

Case `inputs` (plain units): `pn, n1, rmpg, pressure_angle_deg, coe, r, const1, nmis, ng, gammai_min, feei_deg`.

## Output keys (`outputs`)
The program prints one block per misalignment angle; block `n` (0-based) is prefixed `g<n>.`:

| key | meaning |
|---|---|
| `g<n>.misalignment_arcmin` | angle printed in the block header |
| `g<n>.max_kinematic_error_s` | "THE MAXIMUM KINEMATIC ERROR" (arc s); absent if none |
| `g<n>.range_lo_deg`, `.range_hi_deg` | working range for the gear tooth |
| `g<n>.working_range_found` | 1.0, or 0.0 (no range / "MESHING IS DISCONTINOUS") |
| `g<n>.ke[<fee1>]`, `.fee2[..]`, `.rp[..]`, `.rg[..]` | table rows, keyed by pinion angle FEE1 (deg) |
| `g<n>.angle[<lo>]` | working-range search rows, keyed by range start |

Non-finite values are `"NaN"`, `"Inf"`, `"-Inf"`; Fortran `*****` fields are `"OVERFLOW"`. The result JSON also has `exit_code`, `stderr`, `stdout`, `compiler`.

## Coverage (`pipeline/coverage.py`)
`python3 -m pipeline.coverage [case_id ...]` builds each case's generated source with `gfortran -std=legacy -O0 --coverage`, runs it, runs `gcov --json-format`, and writes `out/coverage/<case_id>.json`:
`{"case_id", "file", "complete", "exit_code", "total_source_lines", "lines": {"<line>": count}}`.
Line numbers equal `source/original/tca_program1.f` (substitution keeps the line count; asserted). `lines` holds **executable lines only**: count `0` means executable but never run; comments, declarations and `CONTINUE`/format-only lines are **omitted** (not null). `complete: false` means the program did not exit 0 or wrote no `.gcda` (e.g. `invalid_step_tiny` segfaults, so every executable line shows 0 and the case must not be used as evidence of what ran).

## Flow graph (`pipeline/flow.py`)
`python3 -m pipeline.flow [file.f]` writes `out/flow.json`: `{"routines": [{"name", "start", "end", "labels": {label: line}, "edges": [{"from_line", "to_label", "kind"}], "calls": [{"name", "line"}]}]}`. Kinds: `goto`, `computed_goto`, `arith_if`, `do_end`, `assigned_goto` (one edge per target; shared DO labels give one `do_end` edge per DO). Unlabelled main program is named `MAIN`.

## C# conversion (`dotnet/`, `pipeline/run_csharp.py`)
`dotnet/Legacy.sln`: `Legacy.Calc` (calculation only), `Legacy.Runner` (console: reads a case file, prints the report), `Legacy.Calc.Tests` (xUnit). Tests: `cd dotnet && dotnet test`.

`python3 -m pipeline.run_csharp [case.json ...]` builds the runner (Release), runs `dotnet Legacy.Runner.dll <case.json>` and parses its stdout with the **same** `parse_output` as the Fortran, writing `out/csharp/<case_id>.json` in the shape of `out/fortran` (`compiler` = .NET SDK and runtime; `substitutions` always `[]`). The runner prints the Fortran's report character for character, including gfortran's F-editing (ties to even, `-0.00`, `NaN`, `Inf`, `*****`). Exit codes: 0 report printed; 1 bad case file; 2 inputs need more than the program's 99-element arrays (the Fortran overruns them; `invalid_step_tiny`), message on stderr, nothing on stdout.

Reference data for the C# tests:
- `python3 -m pipeline.routine_reference` → `out/routine_reference.json`: the original FUNC, NONLIN, DECOMP and SOLVE (copied verbatim from line 196 on) linked to a small driver, results printed as hex bit patterns, for bit-exact routine tests.
- `python3 -m pipeline.fedit_reference` → `dotnet/Legacy.Calc.Tests/Fixtures/gfortran_fedit.txt`: about 12,000 values printed by gfortran in F15.7, F7.2, F4.2 and F5.1.

## Source mapping (`pipeline/build_mapping.py`)
`python3 -m pipeline.build_mapping` writes `out/mapping.json`: `[{"fortran": {"file", "start", "end"}, "csharp": {"file", "start", "end", "member"}, "note"?}]`. C# line numbers are found from text anchors, not typed by hand; the script fails if an anchor disappears or if any executable Fortran line (from `out/coverage`) is not inside a mapped range. Run it after editing the C#.

## Comparison (`pipeline/compare.py`)
`python3 -m pipeline.compare` writes `out/validation.json` from `out/fortran` and `out/csharp`. Tolerances (with a `reason` each) are in `pipeline/tolerances.json`, matched by output-key pattern, first match wins. A key present on one side only fails (value `null` on the missing side). Each block also reports `g<n>.unparsed_rows` and `g<n>.duplicate_keys` (parser rows dropped or overwritten); non-zero fails. A case with `"comparison": "exit_class_only"` (in `cases/*.json`) is compared on exit class only (ok/error/crash/timeout). Every failing case needs an entry in `pipeline/discrepancies.json` (category from: conversion_defect, numerical_representation, legacy_defect, incomplete_requirement, test_environment, plus a text note).

## Explanation notes (`out/notes.json`, `pipeline/check_notes.py`)
`out/notes.json` is a list of `{"routine", "start", "end", "kind", "text", "verified", "evidence": [{"type", "ref"}]}`; `kind` is `explanation` or `finding`. Written by hand (AI-drafted, then checked); `python3 -m pipeline.check_notes out/notes.json` prints `OK` or the reasons and exits 1.
Evidence refs, each resolved against the files: `source` `tca_program1.f:L<a>-L<b>`; `coverage` `<case_id>:L<line>=<count>` (count must equal `out/coverage`, case must be `complete:true`); `case` `<case_id>:<key>` (an `outputs` key, `exit_code` or `stderr` of `out/fortran/<case_id>.json`, or `source_note`, `kind`, `inputs.<name>` of `cases/<case_id>.json`) or `csharp:<case_id>:<key>` (`out/csharp`); `mapping` `tca_program1.f:L<a>-L<b>` (an `out/mapping.json` entry containing those lines).
Rules: `verified: true` needs a source ref overlapping the note plus a coverage or case ref; findings must be verified; at most 60 words; no mention of Regal; every number in the text must appear in the note's evidence (resolved values, cited lines and their text); every routine has a note; every executable line (from `out/coverage`) is inside some note.
