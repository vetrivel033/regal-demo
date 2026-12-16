# Step 1: What the program does, routine by routine

Source: `source/original/tca_program1.f` (478 lines, FORTRAN 77). NASA CR-4135, Program I, Litvin & Zhang (1988).
Written by the AI agent from the source alone. **Status of every statement: unverified until an engineer signs it off.** Line numbers are the evidence. Where the source does not settle something, it is listed under "Open questions".

## The physics in one paragraph

A spur pinion is "crowned": its tooth surface is cut so that, instead of the ideal involute, it follows a small designed transmission error (a parabola, `EF = -CONST(1)*FEEP^2/2`, line 209). The program turns the pinion through a series of angles. At each angle it finds where the crowned pinion tooth touches the regular involute gear tooth, by solving five equations that say "the two surfaces share a point and a normal there" (lines 240-244). From the gear angle that results, it works out the **kinematic error**: how far the gear lags or leads where a perfect gear pair would be, in arc-seconds (line 149). It repeats this for 1 to NG misalignment angles (crossed or intersecting shafts), because the point of crowning is to keep that error small and smooth when shafts are misaligned.

## MAIN (lines 23-195)

| Lines | What it does |
|---|---|
| 34-51 | Fixed settings: output unit 6, Newton solver limits (`NC=100` iterations, `EPSI=1e-12` "solved" threshold, `DELTA=1e-3` relative step for numeric derivatives), 5 equations, `DR` = degrees-to-radians. |
| 60-78 | **Inputs, hard-coded** (the program has no READ): diametral pitch `PN`, pinion teeth `N1`, ratio `RMPG`, pressure angle `RKSI`, centre-distance factor `COE`, crowning radius `R`, parabola constant `CONST(1)`, misalignment type `NMIS` (1 crossed, 2 intersecting), number of angles `NG`, angle step `GAMMAI` (arc-min), output step `FEEI`. |
| 88-96 | Pitch radii `RP = N1/(2 PN)`, `RG = RP*RMPG`, centre distance `C = (RP+RG)*COE`. `NCOEF` = number of output steps in one pinion tooth pitch (360/N1 deg divided by FEEI, +0.3 then truncated). `N = 2*NCOEF+1` angles are simulated, spanning two pitches. `FII` = one gear tooth pitch in degrees. |
| 98-124 | Misalignment matrix `S`: identity, then a rotation by `GAMMA` about the y axis (crossed, `NMIS=1`) or about the x axis (intersecting, otherwise). Prints the block header. **Any NMIS other than 1 is treated as intersecting** (line 116 ELSE). |
| 127-145 | Pass `L=1`: solve contact once at zero pinion angle to get the reference gear angle `XIN`, print the table header, then jump out of the angle loop (`GO TO 25`, line 144). This GOTO exits the inner DO 45 loop early and continues to the next `L`. |
| 130-154 | Pass `L=2`: for each pinion angle `X(7)`, set the starting guess (`X(5)` from an arcsin, line 133; `X(2) = X(7)/RMPG`), call NONLIN, then gear angle `X(8)` relative to `XIN`, kinematic error `X(9) = (FEE2 - FEE1/RMPG)*3600` arc-s. Prints FEE1, FEE2, K-ERROR, RP, RG. **Note:** `X(1)`-`X(4)` are reset only once per pass (lines 128-129), so each angle's Newton solve starts from the previous angle's solution. Results depend on that order. |
| 155-165 | Working range search: for each start angle, compares the gear angle one pinion pitch later with one gear pitch `FII`. |
| 166-175 | Finds the first sign change of that error from positive to non-positive. **If none, prints "MESHING IS DISCONTINOUS" and skips to the next misalignment (GOTO 25)**. |
| 176-189 | Picks the side of the sign change with the smaller error, then the max minus min kinematic error over one pitch from there: **the headline result, "THE MAXIMUM KINEMATIC ERROR"**. |

## FUNC (lines 197-250)

Builds the five contact equations `Y(1..5)` from the unknowns in COMMON:
`X(1)` gear surface axial coordinate, `X(2)` gear involute parameter, `X(3)` gear rotation, `X(4)` pinion generating angle (crowning), `X(5)` pinion surface parameter.

- Lines 209-210: designed error function and its derivative.
- Line 218: `GF`, a pressure-angle-like term modified by the designed error (`DACOS`, so its argument must stay in [-1, 1]).
- Lines 226-233: pinion surface point `(XP, YP, ZP)` and normal, swept around the crowning radius `R` by angle `X(4)`.
- Lines 234-239: gear involute point `(XG, YG, ZG)` and normal.
- Lines 240-244: equations: the pinion point rotated by `FEE1` (via `SF`, `CF`) minus the misaligned gear point (via `S`) must be zero in x, y (offset by centre distance `C`), z; plus two normal components.
- Lines 245-246: side outputs `X(10)`, `X(11)`: contact radii on pinion and gear (these are the RP and RG columns printed, not the pitch radii).

## NONLIN (lines 252-288)

Newton-Raphson on the five equations. Each iteration: call FUNC; if every `|Y| <= EPSI` stop (line 265-267); otherwise build the Jacobian by **one-sided backward differences** (`X(J) - DIFF`, line 274) with `DIFF = |X(J)|*DELTA`, or `DELTA` when `X(J)` is exactly zero; solve with DECOMP/SOLVE; update `X`.
**If it does not converge in `NC=100` iterations it returns silently** with the last iterate: no flag, no message. The caller cannot tell.

## DECOMP (lines 292-431) and SOLVE (lines 432-478)

Gaussian elimination with partial pivoting and a condition-number estimate, from Forsythe, Malcolm & Moler (1977), as the comments say. NONLIN ignores `COND`.

## Open questions (for an engineer)

1. **Line 400** reads `T=T+A(I,K)*WORK(K)`. The published Forsythe-Malcolm-Moler DECOMP has `WORK(I)` here. It only affects `COND`, which nothing uses, so results are unaffected. Transcription slip or original? Keep as is (rulebook rule 1).
2. **Silent non-convergence** in NONLIN: should the converted program warn? Behaviour kept identical; the question goes to Regal-equivalent owner.
3. **Line 133** `DASIN(RP*X(7)*SK/R)`: NaN if the argument leaves [-1, 1] (small `R`, large angles). Intended range of `R`?
4. **Arrays sized 99** (line 24): `N` above 99 (small `FEEI`) writes past the end. Fortran does not check; the original can crash or corrupt memory. What should the converted program do?
5. `NMIS` values other than 1 or 2 silently mean "intersecting". Intended?
