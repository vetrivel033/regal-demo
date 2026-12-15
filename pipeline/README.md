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
