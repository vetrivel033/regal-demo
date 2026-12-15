# Transcription log

Source: NASA CR-4135, Program I, printed pp. 65-73 (PDF pages 74-82), file `source/original/tca_program1.f`.

Method: the PDF's embedded OCR text layer was too damaged to use (e.g. `RKSIP20.DO*DR`, `"` for `*`, `O` for `0`, lost lines on printed p. 67). The code was typed by hand from the page images. Every statement was read from the scan; OCR text was used only to cross-check.

Layout choices (not logged as fixes, no change to the code): the printed listing has no column rulers; statements were placed at column 7, labels in columns 1-5, continuation marker `+` in column 6. Two long FORMAT literals (labels 10 and 20) were split across a continuation line so they fit in columns 7-72; the string content (including the run of blanks before `CROSSING ANGLE=` / `INTERSECTING ANGLE=`, whose exact width is not recoverable from the scan) is unchanged except for that blank run being approximate.

## Fixes needed to make the printed code compile

| # | Line (our file) | As printed | As fixed | Reason |
|---|-----------------|------------|----------|--------|
| 1 | 133 (main, `X(5)=`) | `DARSIN(...)` | `DASIN(...)` | `DARSIN` is an IBM/VAX double-precision arcsine name, not a gfortran intrinsic (link error: undefined reference `darsin_`). `DASIN` is the standard double-precision intrinsic. |
| 2 | 218 (FUNC, `GF=`) | `DARCOS(...)` | `DACOS(...)` | Same: `DARCOS` not available in gfortran; `DACOS` is the standard intrinsic. |

No other changes. Misprints in the printed comments (for example `INIUT..`, `AREAL`, `BACA`, `SAIP`, `DIFFEVERTIVE`, `UDDERCUTTING`) were left as printed. The commented-out debug `WRITE` statements are kept as printed; one of them references variables (`A2`, `A3`) that are not defined, which does not matter because it is a comment.

## Verified against scan, kept as printed

| Line (our file) | As printed (and kept) | Note |
|-----------------|-----------------------|------|
| 400 | `110 T=T+A(I,K)*WORK(K)` | Printed p.71 (PDF p.80) shows `WORK(K)`; the analogous loop at line 390 (`80 T=T+A(I,K)*WORK(I)`) uses `WORK(I)`, so line 400 appears to be a misprint: as printed, the sum is a constant in I. Kept as printed. It affects only the condition estimate COND, which the program never uses, so no output depends on it. |
