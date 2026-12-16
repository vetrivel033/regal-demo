# Step 7: Evidence for review

One section per routine. An engineer approves or rejects each section; nothing is "done" until they do.
Checks are against the **live original Fortran**, built with gfortran 13.3, `-std=legacy -O0`, on Linux x86-64. Bit for bit means the 64-bit pattern of every double is identical.

## Summary

| Routine | Fortran lines | C# | Routine check vs live Fortran | Line coverage | Branch outcomes | Status |
|---|---|---|---|---|---|---|
| MAIN | 23-195 | `TcaProgram.Run` | Report text identical in 128 of 129 cases; 7,754 solves bit-exact | 110 of 110 | all reachable taken (1 compiler-generated check unreachable) | Awaiting review |
| FUNC | 197-250 | `Routines.Func` | 20,000 random calls, 0 mismatches (4 produce NaN on both sides) | 100% | 100% | Awaiting review |
| NONLIN | 252-288 | `Routines.Nonlin` | 5,000 random calls, 0 mismatches (626 did not converge, identically on both sides) | 100% | 100% | Awaiting review |
| DECOMP | 292-431 | `Routines.Decomp` | 20,000 random matrices (incl. singular, zero, small-integer), 0 mismatches | 100% | 77 of 78 (see below) | Awaiting review |
| SOLVE | 432-478 | `Routines.Solve` | with DECOMP, 0 mismatches | 100% | 100% | Awaiting review |

Routine-level coverage is gcov `-b` on the Fortran library while the routine checks ran (159 of 159 lines). Main-program coverage is gcov `-b` over the 128 cases where the original exits normally.

## Is the check sharp enough? Planted bugs

Each bug below was put into the C# on purpose, then the checks were run (`mutation_check.py`, result in `out/mutations.json`). All three were caught. The last column shows how many of the 129 printed reports stayed identical with the bug in: a printed-output comparison alone would have missed the first bug completely.

| Planted change | Caught by | Printed reports still identical |
|---|---|---|
| "Fix" DECOMP line 400 to the textbook `WORK(I)` | DECOMP check | 128 of 129 (unchanged) |
| Rewrite `-(RP+RG)*SFP` as `-RP*SFP - RG*SFP` (same algebra, different rounding) | FUNC, NONLIN and trace checks | 124 of 129 |
| Forward instead of backward difference in NONLIN line 274 | NONLIN and trace checks | 6 of 129 |

The second one matters most: a reviewer reading the code would accept it, and the printed 7-decimal report might not show it. Only the full-precision check catches it.

## Every GOTO and what replaced it (rulebook rule 8)

| Line | Fortran | C# |
|---|---|---|
| 144 | `GO TO 25` (leave pass L=1 after the first solve) | `break` out of the angle loop, then `continue` the pass loop (`firstPassDone`) |
| 169 | `GOTO 75` (first sign change found) | `break` with `iFound = i` |
| 175 | `GOTO 25` (meshing discontinuous) | `continue` the pass loop |
| 265 | `GO TO 25` (residual not small yet) | `break` with `allSmall = false` |
| 267 | `GO TO 105` (converged) | `return` |
| 336 | `GO TO 150` (1-by-1 matrix) | `if (n == 1)` block that returns |
| 361 | `GO TO 70` (zero pivot, skip elimination) | `continue` |
| 371 | `GO TO 60` (zero multiplier) | `continue` |
| 387 | `GO TO 90` (first row) | `if (k != 1)` around the sum |
| 393 | `GO TO 160` (exact singularity) | set `cond = 1e32`, `return` |
| 403 | `GO TO 120` (no row swap) | `continue` |
| 456 | `GO TO 50` (1-by-1 system) | `if (n != 1)` block |

## Differences found, by category

| # | What | Category | Decision needed from |
|---|---|---|---|
| 1 | Case `invalid_step_tiny` (output step 0.05 degree): the original needs 721 angles in 99-element arrays, writes past the end and crashes (exit -11, partial report). The C# stops before computing, with exit code 2 and a message saying why. | Existing legacy defect | Regal: keep the guard, enlarge the arrays, or limit the input |
| 2 | Line 400 `WORK(K)` differs from the published algorithm (`WORK(I)`). Only affects `COND`, which nothing uses. Kept as is. | Existing legacy defect (no effect on results) | Regal: confirm keep |
| 3 | **The original cannot be called by two users at once.** Its state lives in COMMON blocks, one copy per process. When the checks ran in parallel against the Fortran library, 20 FUNC calls and 78 whole-program solves gave wrong answers. With checks run one at a time: 0. A controlled test (`ParallelOracleTests`, result in `out/oracle_parallel.json`) now measures it directly: two callers at once give thousands of wrong answers out of 40,000 FUNC calls (the exact count varies with thread timing); one caller gives 0; the C# with two callers gives 0. The C# keeps state per call and has no such limit. | Test environment (and a real limit if the Fortran is ever wrapped as a shared service) | LCM: run Fortran calls one at a time or in separate processes. Regal: note for any "wrap the Fortran" option |
| 4 | DECOMP line 422 `IF (COND.LT.1.D0)` never taken: the estimate is at least 1 in exact arithmetic, so only rounding could trigger it. 20,000 matrices did not. | Unreachable defensive guard, translated literally | None |
| 5 | Line 152 has one gfortran-generated branch (zero-trip check of `J=7,11`) that can never be taken. | Compiler artefact | None |

No conversion defects remained. No numerical-representation tolerance was needed: every value matched bit for bit, so the tolerances in `pipeline/tolerances.json` (written before this run) were never used.

## Open questions from step 1, still open

1. Line 400: keep `WORK(K)`? (above, #2)
2. NONLIN returns silently when it does not converge. In 5,000 random states, 626 did not. Should the converted program warn?
3. Line 133 `DASIN` gives NaN for small `R` or large angles. What is the intended range of `R`?
4. Arrays of 99: what should happen for fine output steps? (above, #1)
5. `NMIS` values other than 1 or 2 mean "intersecting" without warning. Intended?
