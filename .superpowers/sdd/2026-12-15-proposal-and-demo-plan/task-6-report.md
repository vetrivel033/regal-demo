# Task 6 report: Explanations with verification flags

Status: DONE. Commit `bebc0ea` on `proposal-and-demo-plan`. Mirrored to `/mnt/project-files/regal-demo/`.

## Files
- `out/notes.json`: 45 notes (36 explanations, 9 findings). 44 are verified and 1 is unverified.
- `pipeline/check_notes.py`: the checker. `python3 -m pipeline.check_notes out/notes.json` prints `OK`. On failure it prints the reasons and exits 1.
- `tests/test_check_notes.py`: 16 tests.
- `pipeline/README.md`: new section on the notes format, the ref syntax and the rules.

## Notes per routine
| Routine | Notes | Unverified |
|---|---|---|
| MAIN | 20 (6 findings) | 0 |
| FUNC | 7 | 1 |
| NONLIN | 5 (1 finding) | 0 |
| DECOMP | 9 (3 findings) | 0 |
| SOLVE | 4 | 0 |

Every executable line in `out/coverage` falls inside at least one note. A test checks this.

## Findings (all verified, each with source plus execution evidence)
- **a. Line 400 `WORK(K)` vs the published `WORK(I)`.** This only affects COND, which NONLIN never uses. Evidence: source lines 399-401 and 282, coverage `anchor_intersecting_5min:L400=4620`, mapping 395-407.
- **b. Lines 425-426 (label 150) never ran.** They are reached only by `GO TO 150` at line 336 when DECOMP gets a 1x1 matrix, and NONLIN always passes NE=5. Coverage shows a count of 0 in all four cited cases. A test checks that lines 425 and 426 are the only lines never run in any completed case, and that a finding covers them.
- **c. Teeth in the report example (23/40) vs the listing (N1=20, RMPG=2).** The listing values give 2.0360702 (intersecting) and 1.209672 (crossed) arc seconds, against the report's 2.0 and 1.2. Evidence: the anchor cases' `g1.max_kinematic_error_s` and `source_note`. The 23/40 probe (`boundary_teeth_23_ratio_40_23`) finds no working range.
- **d. No input validation.** `invalid_ratio_zero`, `invalid_pressure_90` and `invalid_coe_zero` all exit 0 and print NaN or `*****` overflow fields. The only warning is the floating-point note on stderr.
- **e. 99-element arrays overrun.** `invalid_step_tiny` needs 721 rows; the Fortran exits with -11. The C# exits with code 2 and a clear message (cited as `csharp:invalid_step_tiny:exit_code` and `:stderr`), plus the mapping entry for line 24.
- **f. Two passes of `DO 25 L=1,2` with `GO TO 25`.** Evidence: coverage of lines 140, 144 and 146, and the mapping entries for line 127 and lines 144-145 (`SolveReferenceContact`, then the table loop).
- **Extra: line 158 divides by the constant 2, not by RMPG.** So the "FIND THE WORKING RANGE" window labels are gear angles only when the ratio is 2. In `ratio_1to1` the first label is -9.0 while the gear angle is -18.0020733. The working range itself uses Z and is not affected.
- **Extra: NONLIN gives up silently after NC=100 iterations.** In `invalid_coe_zero`, line 286 ran 9 times out of 76 calls and line 267 ran 67 times. The row is still printed.
- **Extra: label 160 (exact singularity, COND=1E32) is ignored.** SOLVE still divides by the zero pivot. This happened only in `invalid_teeth_zero` and `invalid_pressure_90`.

## Engineering meanings I was unsure of
- **FUNC lines 211-225 (GF, T3), marked `verified:false`.** I described what the code does: with DEF=0, GF equals RKSI. I also said GF "appears to be" the pinion profile angle, adjusted for the error-function slope. I have not checked GF and T3 against the report's derivation.
- **Things I described only mechanically and did not name in theory terms:**
  - The profile point (X11, Y11).
  - The individual roles of X(2) and X(3). I only say their sum is printed as FEE2. The C# calls them GearSurfaceParameter and GearRotation.
  - The meaning of the starting guess for X(5) (`DASIN(RP*X(7)*SK/R)`).
- **Interpretations I did state, marked verified.** Each was checked against the source arithmetic and the run outputs:
  - The pinion surface is a surface of revolution about an axis at distance R. The arithmetic is `XP+R = (X11+R)cos`, `ZP = (X11+R)sin`, and the line 59 comment agrees.
  - NMIS=1 is a rotation about y, the line of centers, which gives crossed axes. NMIS=2 is a rotation about x, which gives intersecting axes.
  - K-ERROR is the gear's deviation from an exact tooth-ratio drive.
  - ERROR(I)=0 means the error is equal at both ends of the one-pitch window. The note states the condition this needs: 360/N1 must be a whole number of steps.
  - I deliberately did not use the term "transfer point".

## Checker design
These are additions beyond the brief's interface:
- **Evidence types.** There is a fourth type, `mapping` (`tca_program1.f:L<a>-L<b>`). It resolves to an `out/mapping.json` entry that contains those lines; finding f needed it to cite the mapping.
- **Case refs.** A `case` ref also accepts:
  - `exit_code` and `stderr` from the run result
  - `source_note`, `kind` and `inputs.<name>` from `cases/<id>.json`
  - a `csharp:` prefix, which reads from `out/csharp`
- **Coverage refs.** A ref to a `complete:false` case is rejected.
- **Verified notes.** A note with `verified:true` needs a source ref that overlaps its own lines, plus a coverage or case ref. A finding must be verified. The optional field `kind` is either `explanation` or `finding`.
- **Numbers in text.** Every number in a note's text must appear in that note's resolved evidence: values, cited line numbers, or the text of cited lines. This is how decision 4 is enforced. The report's 2.0, 1.2, 23 and 40 pass because they appear in the anchor and 23/40 cases' `source_note` fields.
- **Other text rules.** At most 60 words, and no mention of "Regal".

## TDD evidence
- **RED.** `pytest tests/test_check_notes.py` failed with `ModuleNotFoundError: No module named 'pipeline.check_notes'`.
- **Partway.** After implementing the checker, 12 tests passed and 3 failed because `out/notes.json` did not exist yet. A fourth failure was a wrong expectation in my own test: L475 really is 660, so I changed the test to use count 1.
- **First checker run on the drafted notes.** It found 4 numbers missing from their evidence (for example "Pass 2" and "X(4)"). I fixed these by citing the lines that contain them.
- **GREEN.** The full suite passes: `pytest tests` gives 60 passed, and the checker prints `OK` with exit 0.

## Concerns
- **Note count.** 45 is the top of the 25-45 range.
- **Overlapping ranges.** Findings overlap explanation ranges on purpose: lines 24, 60-62, 60-78, 127-145, 158, 286-288 and 399-401. The explorer needs to show more than one note per line.
- **Scope of coverage evidence.** Coverage counts are tied to the current `out/coverage`. If coverage is regenerated with different builds, the refs will need updating, and the checker will flag any that no longer match.
- **The script that generated notes.json was not committed.** It was `/tmp/notesgen/gen.py`. `out/notes.json` is the maintained artifact.

## Fix round 1

Changes:
- Finding 1: note 3 (MAIN L60-L62, out/notes.json) now says the cause is the 1 degree step not dividing the pitch for 23 teeth (ANGLE stays near 8.6231474, below FII); added evidence refs source L93-L96, `boundary_teeth_23_ratio_40_23:g0.angle[0.0]`, `:inputs.feei_deg`; trimmed the opening to stay within 60 words. `cases/boundary_teeth_23_ratio_40_23.json` source_note reworded likewise. source_note is not copied into any run output, so no runner re-run was needed.
- Finding 2: DECOMP note (L399-L401) reworded: WORK(K) is constant in I; analogous loop at line 390 uses WORK(I); "appears to be a misprint"; no claim about the book. Added source ref L388-L390. Same rewording in source/TRANSCRIPTION_LOG.md, pipeline/build_mapping.py and out/mapping.json (regenerated, 75 entries), and the comment in dotnet/Legacy.Calc/LuDecomposition.cs (comment only). verified:true kept (source + coverage L400=4620).

Commands:
- `python3 -m pytest tests/test_check_notes.py -q` -> 16 passed
- `python3 -m pipeline.check_notes out/notes.json` -> OK
- `python3 -m pipeline.build_mapping` -> 75 entries
- `dotnet test dotnet/Legacy.sln` -> Failed 2, Passed 51 (anchor_intersecting_5min, anchor_crossed_5min "Every_printed_value_matches_Fortran": key-list mismatch at g0.angle[0.0]). Identical result with my changes stashed, so pre-existing and unrelated to this round (comment-only C# change); flagged for the controller.
