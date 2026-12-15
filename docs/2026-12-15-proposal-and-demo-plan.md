# Regal Fortran Demo and Assessment Proposal: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a precomputed, static Vercel demo that untangles real public legacy Fortran and proves a C# conversion matches it case by case, plus a paid assessment proposal as a Claude Doc.

**Architecture:** A local pipeline (gfortran + gcov + Python + .NET 8) produces JSON evidence files; a static Vite/React site reads only those JSON files. Nothing runs live. The proposal is written separately in Claude Docs.

**Tech Stack:** gfortran/gcov (apt), Python 3 + pytest, .NET 8 SDK + xUnit (C#), Vite + React + TypeScript + Vitest, Vercel (static), Claude Docs.

**Spec:** `/mnt/project-files/design/2026-12-15-proposal-and-demo-design.md`

## Global Constraints

- No hand-typed numbers on the site: every number comes from a pipeline-generated JSON file.
- No live AI, no upload/paste box, no backend server, no Regal code.
- Source code must be real legacy Fortran, public domain or redistributable; provenance shown on the site.
- Transcription fixes only to make printed code compile; every fix logged in `source/TRANSCRIPTION_LOG.md` and shown on the site.
- AI-drafted explanations carry `verified: true|false`; unverified notes are visually labeled "unverified", never shown as fact.
- No slide 2 stats; no claim of prior Fortran migration; team text says a Fortran specialist is being brought in.
- Gear-source cutoff: Fri 18 Dec 2026, then fallback (Netlib/SLATEC public-domain engineering Fortran), stated on the site.
- Target: C# on .NET 8. Site deployed as an open, unlisted Vercel URL with `noindex`.
- Discrepancy categories (exact strings): `conversion_defect`, `numerical_representation`, `legacy_defect`, `incomplete_requirement`, `test_environment`.
- Work dir: `/home/user/regal-demo` (local git). Mirror to `/mnt/project-files/regal-demo/` at the end of every task (container disk is not permanent).

## Review Focus

1. **Fortran that writes Infinity/NaN or `*****` overflow fields** — parser must record them as non-finite/overflow, not crash; compare treats matching non-finite as pass. Test in Task 2 and Task 5.
2. **Computed GOTO, arithmetic IF and shared DO-termination labels** — flow graph must include every target, not just plain `GO TO n`. Test in Task 3.
3. **A test case that the Fortran rejects (invalid input path)** — must still appear in validation with both programs' error behavior compared. Test in Task 5.
4. **Lines with zero coverage in every case** — explorer must show them as "never executed in our tests", not hide them. Test in Task 6.
5. **Projector-sized screens (1280×720)** — every page readable without horizontal scroll except the code panes. Checked in Task 7.

---

### Task 1: Pick and secure the source program

**Files:**
- Create: `source/original/*.f`, `source/PROVENANCE.md`, `source/TRANSCRIPTION_LOG.md`, `scripts/setup.sh`

**Interfaces:**
- Produces: compilable Fortran under `source/original/`; `scripts/setup.sh` installs gfortran, gcov, .NET 8 SDK, pytest.

- [ ] **Step 1:** Write `scripts/setup.sh` (apt `gfortran`; .NET 8 SDK from packages.microsoft.com; `pip install pytest`). Run it. Expected: `gfortran --version` and `dotnet --version` (8.x) both print.
- [ ] **Step 2:** Check TLIFE (DTIC ADA290436) and DANST (DTIC ADA313207) for a printed listing. DTIC is blocked in the container: use the person's device browser (`mcp__remote-devices__Claude_Browser__*`) to download into a connected folder, then stage. Also search NASA NTRS for other gear reports with listings (download via the `sti-public` S3 redirect URL).
- [ ] **Step 3:** Choose: first gear listing that meets the spec criteria (300–2,000 lines in the converted part, GOTOs, deterministic output). If none by 18 Dec, take the fallback (a QUADPACK or similar Netlib routine set plus a small driver) and record why.
- [ ] **Step 4:** Transcribe/OCR into `source/original/`; log each fix in `TRANSCRIPTION_LOG.md` (line, as printed, as fixed, reason). Write `PROVENANCE.md` (title, report number, authors, year, URL, distribution statement).
- [ ] **Step 5:** Run `gfortran -std=legacy -O0 -o build/legacy source/original/*.f`. Expected: builds with no errors.
- [ ] **Step 6:** Tell the person which program was chosen and why (one message). Commit.

### Task 2: Fortran baseline runner

**Files:**
- Create: `cases/*.json`, `pipeline/run_fortran.py`, `pipeline/parse_output.py`, `tests/test_parse_output.py`, `tests/test_run_fortran.py`

**Interfaces:**
- Consumes: `build/legacy` from Task 1.
- Produces: `parse_output(text: str) -> dict[str, float | str]` (non-finite as `"NaN"`, `"Inf"`, `"-Inf"`; overflow `*****` as `"OVERFLOW"`); `run_case(case_path: Path) -> dict` writing `out/fortran/<case_id>.json` with keys `case_id`, `inputs`, `outputs`, `exit_code`, `stderr`, `compiler` (version + flags string).

- [ ] **Step 1:** Write `cases/` with 15–30 cases: `{"id", "kind": "normal"|"boundary"|"invalid", "inputs": {...}, "source_note"}`. Normal cases use the report's own example values where it gives them.
- [ ] **Step 2:** Write failing tests: `test_parses_plain_numbers`, `test_parses_nan_and_inf`, `test_parses_overflow_stars_as_overflow` (input line `" STRESS = *********"` → `{"STRESS": "OVERFLOW"}`), `test_run_case_is_deterministic` (two runs of one case give identical JSON).
- [ ] **Step 3:** Run `pytest tests/test_parse_output.py tests/test_run_fortran.py -v`. Expected: FAIL (module missing).
- [ ] **Step 4:** Implement both functions; input files generated in the program's own input format per case.
- [ ] **Step 5:** Run the tests. Expected: PASS. Run all cases; expected one JSON per case in `out/fortran/`.
- [ ] **Step 6:** Commit and mirror.

### Task 3: Execution evidence and control-flow graph

**Files:**
- Create: `pipeline/coverage.py`, `pipeline/flow.py`, `tests/fixtures/flow_*.f`, `tests/test_flow.py`, `tests/test_coverage.py`

**Interfaces:**
- Produces: `collect_coverage(case_id: str) -> dict[int, int]` (source line → execution count, via build with `--coverage` and `gcov`), written to `out/coverage/<case_id>.json` as `{"file": str, "lines": {line: count}}`; `build_flow(path: Path) -> dict` written to `out/flow.json` as `{"routines": [{"name", "start", "end", "labels": {label: line}, "edges": [{"from_line", "to_label", "kind": "goto"|"computed_goto"|"arith_if"|"do_end"|"assigned_goto"}]}]}`.

- [ ] **Step 1:** Write fixtures and failing tests: `test_plain_goto_edge`, `test_computed_goto_has_all_targets` (`GO TO (10,20,30), I` → 3 edges), `test_arith_if_has_three_targets` (`IF (X) 10,20,30`), `test_shared_do_label` (two nested DOs ending at `100 CONTINUE` → both `do_end` edges), `test_coverage_zero_lines_present` (never-run lines appear with count 0).
- [ ] **Step 2:** Run `pytest tests/test_flow.py tests/test_coverage.py -v`. Expected: FAIL.
- [ ] **Step 3:** Implement. Fixed-form rules: columns 1–5 label, column 6 continuation, `C`/`*` in column 1 comment.
- [ ] **Step 4:** Run tests. Expected: PASS. Run on the real source; check edge count against a manual count of `GO TO` occurrences.
- [ ] **Step 5:** Commit and mirror.

### Task 4: C# conversion and source mapping

**Files:**
- Create: `dotnet/Legacy.Calc/` (class library), `dotnet/Legacy.Runner/` (console), `dotnet/Legacy.Calc.Tests/` (xUnit), `out/mapping.json`

**Interfaces:**
- Consumes: `cases/*.json`, `out/fortran/*.json`.
- Produces: `Legacy.Runner <case.json> <out.json>` writing the same JSON shape as Task 2 (with `compiler` = .NET version); `out/csharp/<case_id>.json`; `out/mapping.json` as `[{"fortran": {"file", "start", "end"}, "csharp": {"file", "start", "end", "member"}}]`.

- [ ] **Step 1:** Write failing xUnit tests, one per converted routine, asserting outputs for 2 normal cases equal the Fortran values from `out/fortran` within 1e-9 relative.
- [ ] **Step 2:** Run `dotnet test`. Expected: FAIL.
- [ ] **Step 3:** Convert: structured C# with no `goto`, calculation separated from I/O, `double` where Fortran used `REAL*8`, `float` where it used default `REAL` (preserve precision; record choice in mapping notes). Build `mapping.json` as you go.
- [ ] **Step 4:** Run `dotnet test`. Expected: PASS. Run the runner over all cases.
- [ ] **Step 5:** Commit and mirror.

### Task 5: Comparison and discrepancy register

**Files:**
- Create: `pipeline/tolerances.json`, `pipeline/compare.py`, `tests/test_compare.py`

**Interfaces:**
- Consumes: `out/fortran/`, `out/csharp/`.
- Produces: `compare_case(f: dict, c: dict, tol: dict) -> dict` and `out/validation.json` as `{"environment": {...}, "cases": [{"case_id", "kind", "outputs": [{"name", "fortran", "csharp", "abs_diff", "rel_diff", "tolerance": {"abs", "rel"}|{"exact": true}, "pass"}], "pass", "discrepancy": null|{"category", "note"}}]}`.

- [ ] **Step 1:** Failing tests: `test_within_rel_tolerance_passes`, `test_outside_tolerance_fails`, `test_exact_field_requires_equality`, `test_matching_nan_passes`, `test_nan_vs_number_fails`, `test_invalid_case_compares_exit_behavior` (both programs reject → pass), `test_unknown_category_rejected`.
- [ ] **Step 2:** Run `pytest tests/test_compare.py -v`. Expected: FAIL.
- [ ] **Step 3:** Implement. Pass if `abs_diff <= abs OR rel_diff <= rel`. Each tolerance in `tolerances.json` has a `reason` string.
- [ ] **Step 4:** Run tests. Expected: PASS. Generate `validation.json`; every failing case gets a discrepancy with a category from Global Constraints.
- [ ] **Step 5:** Commit and mirror.

### Task 6: Explanations with verification flags

**Files:**
- Create: `out/notes.json`, `pipeline/check_notes.py`, `tests/test_check_notes.py`

**Interfaces:**
- Produces: `out/notes.json` as `[{"routine", "start", "end", "text", "verified": bool, "evidence": [{"type": "source"|"coverage"|"case", "ref": str}]}]`.

- [ ] **Step 1:** Failing tests: `test_verified_note_needs_evidence`, `test_note_lines_inside_routine`, `test_every_routine_has_a_note`.
- [ ] **Step 2:** Run. Expected: FAIL. Implement `check_notes.py`. Run. Expected: PASS.
- [ ] **Step 3:** Draft notes per block; mark `verified: true` only after checking against source and a coverage/case reference. Run `python pipeline/check_notes.py out/notes.json`. Expected: `OK`.
- [ ] **Step 4:** Commit and mirror.

### Task 7: Static site

**Files:**
- Create: `site/` (Vite React TS), `site/src/data/` (copied from `out/` by `scripts/export_data.sh`), pages `Overview`, `LogicExplorer` (source with GOTO arrows + flow diagram per routine + per-case highlighting), `SideBySide`, `Validation`, `AssessmentMap`; `site/public/robots.txt` (`Disallow: /`); `<meta name="robots" content="noindex">` in `index.html`.

**Interfaces:**
- Consumes: `flow.json`, `coverage/*.json`, `mapping.json`, `validation.json`, `notes.json`, `PROVENANCE.md`, `TRANSCRIPTION_LOG.md`.

- [ ] **Step 1:** Failing Vitest tests: `jumpsInto(label)` returns all edge sources incl. computed GOTO; `LogicExplorer` marks zero-count lines "never executed in our tests"; unverified note renders the "unverified" label; `Validation` row count equals `validation.cases.length`; no numeric literal from data appears hard-coded (snapshot uses fixture data).
- [ ] **Step 2:** Run `npm test`. Expected: FAIL. Implement pages. Run. Expected: PASS.
- [ ] **Step 3:** `npm run build`; serve `dist/`; screenshot every page at 1280×720 and check readability (Review Focus 5).
- [ ] **Step 4:** Overview copy states: public code, source and year, precomputed, not Regal code, not a claim of prior Fortran migration. AssessmentMap ties each step to proposal deliverables (§6.3 of spec).
- [ ] **Step 5:** Commit and mirror.

### Task 8: Deploy to Vercel

- [ ] **Step 1:** Deploy `site/dist` as a new Vercel project via the Vercel MCP (`create_project` / `create_deployment`); confirm with the person which Vercel team before creating anything.
- [ ] **Step 2:** Fetch each page URL; expected 200 and the `noindex` meta present.
- [ ] **Step 3:** Send the person the URL.

### Task 9: Paid assessment proposal (Claude Doc)

- [ ] **Step 1:** Create the Claude Doc with spec §6 sections 1–10 as pending blocks.
- [ ] **Step 2:** Fill sections, reusing brief §02/§04/§06/§08 text where sound; fee/duration as visible placeholders `[LCM to confirm: fee]`, `[LCM to confirm: duration]`; commercials per spec §8 (standalone fixed fee, stop-anytime after, fee credited to phase 2, phase 1 of a single SOW); team: named lead placeholder + "Fortran specialist being brought in".
- [ ] **Step 3:** Scan for forbidden content (slide 2 stats, Fortran track-record claims, invented numbers). Expected: none.
- [ ] **Step 4:** Send the person the link; target internal review by 30 Dec.
