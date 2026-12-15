# Regal Rexnord: paid assessment proposal and Fortran demo — design

Date: 15 Dec 2026. Owner: Shan (LowCodeMinds). For: Jan 7, 2027 call with Robin Olson, Director of Engineering, Engineered Gear Group, Regal Rexnord.

## 1. Intent and why

Robin's team has 4–5 active Fortran engineering programs (gear geometry, gear cutting guidance for the shop) moving to Visual Studio/.NET. Her stated pain is tracing execution order through GOTOs and inline logic. LCM wants to become the partner that owns part of that migration.

Two problems to solve before Jan 7:

1. **The wrong document went out.** The existing 8-page brief pitches a pilot. Udom and Karl now want a *paid assessment* (document the Fortran logic, map dependencies, produce a migration plan), set up as phase 1 of one larger SOW.
2. **LCM has no Fortran track record.** Its only reference is COBOL-to-.NET. Robin chairs ISO's gear standards technical committee and will check details.

Success on Jan 7: Robin agrees to a paid assessment (or names the next step and owner toward it), and LCM looks credible on Fortran because it showed real work on real Fortran, live.

## 2. Deliverables

- **A. Paid assessment proposal**: a Claude Doc (exportable to Word/PDF), sent to Robin before or after the call.
- **B. Demo website**: a static site on Vercel. Robin gets the link and can explore it herself after the call. Presented live on the call.

## 3. Goals, non-goals, anti-goals

Goals
- Demo shows the two things Robin cares about: (1) untangling legacy control flow with evidence, (2) proving converted .NET code gives the same numbers as the Fortran, case by case, with tolerances.
- Demo mirrors the method in the proposal, so the demo *is* a miniature of the assessment she would be buying.
- Proposal is defensible line by line in front of an expert.

Non-goals
- No live AI on the site, no code upload/paste box, no backend server.
- No Regal code is used or requested for the demo.
- No UI modernization or database migration in the demo (calculation logic only).
- Not converting a whole large program if a bounded, self-contained part makes the point.

Anti-goals (a failure even if it "works")
- Any fake: Fortran written by us and presented as legacy, numbers not actually produced by running the code, test results edited by hand.
- AI-generated explanations shown as fact without being checked against the code and execution.
- Repeating the deck's unverified claims (slide 2 stats) or implying prior Fortran migration work.
- A demo that breaks or stalls on the call.

## 4. Approaches considered

1. **Guided walkthrough, precomputed (CHOSEN).** Run the real Fortran and the C# conversion locally, capture everything as data, serve a static site. Nothing runs live, every number is real, no server needed.
2. **Live "paste your Fortran" AI tool.** Rejected: unpredictable output in front of an expert, needs server and API key, invites Regal to share proprietary code before any security agreement (the brief itself forbids that).
3. **Option 1 plus live input editing** (Robin changes gear inputs, both versions re-run). Deferred: needs the Fortran hosted on a server. Possible follow-up if time allows.

Shan picked option 1 on 15 Dec.

## 5. Demo design (B)

### 5.1 Source program
Must be: real legacy code (FORTRAN IV or 77), public domain or clearly redistributable, an engineering calculation (gear-related strongly preferred), with real GOTO / arithmetic IF / COMMON usage, roughly 300–2,000 lines for the converted part, compilable with gfortran, deterministic numeric output.

Search status (15 Dec): NASA/Army gear reports are the best source (US government work, "unclassified – unlimited"). Checked so far without a printed listing: NASA CR-4201 (gear optimization), TM-82614, TM-105392, TM-106329, Cornell 1981 compliance paper. Still to check: TLIFE (DTIC ADA290436), DANST (DTIC ADA313207), other NASA TN-D/TM gear reports from the 1970s–80s. NASA PDFs can be downloaded from the sti-public S3 bucket; DTIC is blocked from the build environment.

Cutoff (Claude's call): if no usable gear listing is in hand by Fri 18 Dec, use the fallback. DTIC files (TLIFE, DANST) can be fetched through Shan's own browser on their device if needed.

Fallback, in order: (a) a gear program listing from a university thesis with a clear licence; (b) public-domain engineering Fortran with heavy GOTO use (e.g. SLATEC/Netlib routines such as QUADPACK) — real and credible, but not gear, and we say so.

Scanned listings will need transcription from OCR. Transcription errors get fixed only to make the code compile as printed, and every fix is logged and shown on the site.

The site states plainly: where the code came from, that it is public, and that it is not Regal code.

### 5.2 Local pipeline (builder's evidence)
1. Get the source compiling with gfortran; record compiler version and flags (e.g. `-std=legacy`, real precision flags).
2. Build a test set: normal design cases (values from the source report's own examples where available), boundary cases (near interference/threshold limits), invalid inputs. Aim for 15–30 cases.
3. Run the Fortran on every case; capture outputs.
4. Capture which lines/branches actually executed per case (gcov line counts or equivalent). This is the evidence behind the logic map.
5. Recover control flow: for each routine, label → jump graph, plain-English explanation of each block. AI may draft explanations; each one is marked *verified* (checked against code and execution evidence) or *unverified*. Nothing unverified is shown as fact.
6. Convert the calculation logic to C# (.NET 8 class library + console runner), structured code with no GOTOs, keeping a source-to-target mapping (Fortran line ranges ↔ C# methods).
7. Run C# on the same cases; compare each output with an absolute/relative tolerance per output; classify every difference using the brief's categories (conversion defect, numerical representation, legacy defect, incomplete requirement, test environment).
8. Export everything to JSON the site reads. Results are reproducible by re-running the pipeline; the site never contains hand-typed numbers.

C# chosen over VB.NET because it is the more common target and Regal has not decided; the site notes this.

### 5.3 Site pages
1. **Overview** — what this is, where the code came from, what was done, honest scope note (public code, precomputed, not Regal's, not a claim of prior Fortran migration).
2. **Logic explorer** — Fortran source with GOTO jumps drawn as arrows; click a label to see what jumps to it and where it goes; a flow diagram per routine; pick a test case to highlight the lines that actually ran; plain-English notes with verified/unverified tags.
3. **Side by side** — Fortran and C# next to each other, linked by the mapping; click a Fortran block, see its C# equivalent.
4. **Validation** — table of every test case: inputs, Fortran output, C# output, difference, tolerance, pass/fail, discrepancy note. Compiler and environment details shown.
5. **How this maps to an assessment** — one page tying each demo step to a deliverable in the proposal.

Look: clean, engineering-report style, readable on a shared screen. Desktop first.

### 5.4 Hosting and access
Static build (builder's choice of framework) deployed to Vercel. No server. Open unlisted URL (see §8); add `noindex` so search engines skip it.

## 6. Proposal design (A)

Paid assessment proposal, reusing the brief's strong technical sections (approach, validation, safeguards, security) and dropping the pilot framing. Sections:
1. Purpose and what Regal gets
2. Our understanding (from Nov 30 call)
3. Assessment scope: application inventory and build baseline; dependency and shared-module register; logic recovery for agreed programs (execution paths, evidence, open questions); target design options (direct conversion vs keeping some Fortran behind interfaces); test baseline and tolerance approach; migration plan with work packages, sequencing and effort *ranges*; risk register
4. Method (condensed from brief §02, §04, §06) with a pointer to the demo as a worked example
5. What we need from Regal (people, access, source, test data, tolerances)
6. Team (named technical lead; Fortran specialist being brought in, stated plainly)
7. Timeline and gates
8. Commercials: fee, payment terms; how the assessment becomes phase 1 of a single program SOW (Udom's preference)
9. Security, IP and AI use (from brief §08)
10. Next steps after Jan 7

Timing (Claude's call): full draft ready for internal review by ~Dec 30; sent to Robin after the Jan 7 call, updated with whatever was agreed there. On the call, the demo and the spoken outline carry it.

Rules: no invented numbers. Price, duration, team names stay as marked placeholders until LCM supplies them. No slide 2 stats. No claim of prior Fortran migrations.

## 7. Constraints
- Deadline: Jan 7, 2027; demo and proposal ready for internal review by ~Dec 30.
- Build environment cannot reach DTIC; NASA files via S3 mirror only.
- Inputs: the brief is /mnt/project-files/Regal_Rexnord_Technical_Context_and_Pilot.pdf (text-extractable; proposal reuses its §02, §04, §06, §08 and the discrepancy categories in §05). Deck: /mnt/project-files/Engineering Application Modernization.pdf. Email chain: /mnt/project-files/engagement summary.pdf (image-only). Earlier review: Claude Doc https://claude.ai/artifact/829hpzwe1ZwBBjPy3vwyAN.

## 8. Decisions from Shan (15 Dec)
- **No Fortran specialist at LCM.** Team section says plainly that a Fortran specialist is being brought in for the engagement. No placeholder name. Method claims stay worded as approach, not track record; the demo is the evidence.
- **Pricing/framing:** standalone fixed-fee paid assessment. Regal can stop after it; if they continue, the fee is credited toward phase 2. Presented as phase 1 of a single program SOW. Scope: the 4–5 active programs, depth per program agreed on Jan 7. Fee and duration stay as marked placeholders for Udom/Karl.
- **Demo access:** open, unlisted Vercel URL for now (no password). Site holds only public code. Can be locked later.

## 9. Left to the builder
Site framework, diagram library, visual details, test-case count within the range, exact tolerances (justified per output), choice of which routines to convert if the program is large.
