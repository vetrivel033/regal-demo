# Provenance of the demo source program

## What it is
Program I ("Kinematic error of a regular involute gear meshing with a pinion crowned based on predesigned kinematic error function") from the tooth contact analysis (TCA) programs in the report below. It simulates meshing of a crowned spur pinion with an involute gear, with optional axis misalignment, and reports the transmission (kinematic) error and the working range of one tooth. About 478 lines of FORTRAN 77 (307 non-comment lines): the main program, `FUNC` (contact-point equations), `NONLIN` (Newton-Raphson solver), and `DECOMP`/`SOLVE` (Gaussian elimination with condition estimate).

## Source document
- Title: *Spur Gears: Optimal Geometry, Methods for Generation and Tooth Contact Analysis (TCA) Program*
- Report numbers: NASA Contractor Report 4135; AVSCOM Technical Report 88-C-002
- Authors: Faydor L. Litvin and Jiao Zhang, University of Illinois at Chicago Circle
- Year: 1988 (NASA Scientific and Technical Information Division). Prepared for Propulsion Directorate USAARTA-AVSCOM and NASA Lewis Research Center under Grant NAG3-655.
- NTRS record: https://ntrs.nasa.gov/citations/19880013832 (NTRS ID 19880013832). PDF: https://ntrs.nasa.gov/api/citations/19880013832/downloads/19880013832.pdf (134 pages)
- Listing location: Appendix, "Flowcharts and Program", Program I, printed pp. 65-73.
- Distribution statement on the report documentation page: "Unclassified - Unlimited", Subject Category 37. It is a US government-funded report distributed without restriction by NASA.

## Third-party code inside it
`DECOMP` and `SOLVE` are printed in the report with a credit to Forsythe, Malcolm and Moler, *Computer Methods for Mathematical Computations* (Prentice-Hall, 1977). They are part of the NASA-distributed listing. We have not separately cleared the book's own copyright. For the demo they are reproduced as printed in the NASA report, with that credit visible in the code comments.

## Not Regal code
This program has no connection to Regal Rexnord. It is public code from a government report, used only to demonstrate the method.

## How we obtained and transcribed it
The PDF was downloaded from NASA NTRS (via the sti-public storage redirect). The embedded text layer is badly garbled, so the code was typed by hand from the page images. The only edits beyond transcription are two intrinsic function names changed so gfortran can link; see `TRANSCRIPTION_LOG.md`. File: `source/original/tca_program1.f`.

## What is in the code (counts for our file)
- GO TO / GOTO statements: 12 (incl. `GO TO 25` that exits an inner DO into the outer loop's terminal CONTINUE, and a jump out of a DO to label 75)
- Arithmetic IF: 0. Computed GO TO: 0. (Honest limit: control flow here is plain GO TO, logical IF, block IF/ELSE and shared DO terminal labels, e.g. `DO 5 I` / `DO 5 J` share label 5.)
- COMMON statements: 5 (two named blocks, `/BLOCA1/` and `/BLOCA2/`, declared in three routines)
- Inputs are hard-coded constants in the main program (no READ); test cases will need controlled edits of those constants by the pipeline.

## Why this one (selection record, 15 Dec 2026)
Candidates checked:
- Previously ruled out (no printed Fortran listing): NASA CR-4201, TM-82614, TM-105392, TM-106329, Cornell 1981 spur gear compliance paper (NTRS 19830011871).
- TLIFE (DTIC ADA290436) and DANST (DTIC ADA313207): could not be fetched. DTIC is blocked from the build container and the web-fetch tool returned a client error. The device-browser route was not used because no folder is connected on the person's device. Status: unchecked, not ruled out.
- NASA CR-3967 (Savage and Brikmanis, 1986, NTRS 19860015519, helicopter transmission life): has a ~99-page Fortran listing, and is gear related. Not chosen: the listing is interactive (prompts and `READ` for answers), about 4,000 lines of poor OCR, so a deterministic automated test set would need heavy changes to the program, and the transcription effort is much larger.
- NASA CR-4135 (chosen): a printed FORTRAN 77 listing with a gear calculation that is pure computation (no interactive input), has GO TO, COMMON and shared DO labels, and compiles after two logged fixes. Runs deterministically (two runs byte-identical).
- Other hits from a quick NTRS search (19870011119, 19920007117, 19910022334, 19840017959) were not examined further because CR-4135 already met the criteria.
Size caveat: the converted part is about 478 listing lines (307 non-comment), at the low end of the 300-2,000 target. Programs II-V of the same report (pinion surface, undercutting, contact ellipse) are available for extension if more material is wanted.
No fallback (QUADPACK etc.) was needed; the cutoff of 18 Dec was not reached.
