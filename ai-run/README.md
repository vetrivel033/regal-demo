# Timed AI conversion run: NASA CR-4135 Program I, Fortran 77 to C# (.NET 8)

Run on 16 Dec 2026 by one AI coding agent (Claude Opus 5.5 in Claude Code), with no human writing code. The goal was to measure what the process in the Jan 7 deck actually takes, on a real program, and to record the evidence an engineer would review.

## Result in one paragraph

The C# conversion matched the original Fortran **bit for bit** in every check, on the first attempt. That covered 45,000 random calls to individual routines, every one of the 7,754 contact solves in 128 whole-program runs, and the printed report, which was **character-for-character identical in 128 of 129 cases**. The remaining case is a crash in the original program, which the C# version replaces with a clear error message. The tests ran every line of the original and both sides of every branch it can actually take. The check is sharp: it caught all 3 bugs planted on purpose, including an algebraically equivalent reordering of one formula. It also found one real problem: the original Fortran gives wrong answers when it is called by two users at once.

## Time (agent wall clock, from the container clock, checked against GitHub's server time)

| Stage | Finished (UTC) | Elapsed |
|---|---|---|
| Go-ahead received | 06:30:12 | |
| Toolchain installed (gfortran 13.3, .NET 8, gcov) | 06:31:34 | 1.4 min |
| 1. Plain-English explanation with open questions | 06:32:47 | 1.2 min |
| 2. Conversion rulebook (14 rules) | (with step 1) | |
| 3. Fortran routines built as a library callable from C# | 06:36:36 | 3.8 min, together with step 4 |
| 4. Literal C# conversion, routine-level checks passing | 06:36:36 | |
| 5. Whole-program comparison harness, first full pass | 06:38:16 | 1.7 min |
| 6. 100 AI-generated cases, full-precision trace, parallel-call finding | 06:39:12 | 0.9 min |
| 7. Evidence write-up | 06:40:19 | 1.1 min |

**About 9 minutes of agent time from the first logged step to the evidence pack (10 minutes counting the compiler install), for 478 lines of Fortran.** Human time: zero so far. The engineering review of this pack is still to do, and it is the real cost (see "What this does and does not show").

**AI cost:** not measurable from inside the session. The token count for this run is in the Claude account's usage view. My estimate, not measured: a few tens of dollars at most for a program this size; the published 140K-line NICAM port cost about USD 5,600.

## What this does and does not show

- **Not a cold start.** The test harness (Fortran runner, output parser, 29 test cases, tolerances) was built by the same AI the day before for the demo site. That build, including a first C# conversion and the site, took about 75 minutes of commit history (11:46 to 12:59 UTC on 15 Dec). The conversion in this folder was written fresh, without reading that earlier C#. A fair estimate for this program from nothing is **1 to 2 hours of agent time**.
- **Small, clean program.** 478 lines, 5 routines, 2 COMMON blocks, no file I/O, no EQUIVALENCE, all double precision. Regal's code will be larger and messier. Published 2026 ports of 74K to 140K lines took 17 to 23 days. Time does not scale linearly; review effort and unclear requirements grow faster than code size.
- **Review is the bottleneck.** The agent produced this in minutes. An engineer reading the evidence below properly would take hours. That is where LCM's process has to save Regal time.

## Files

| File | What it is |
|---|---|
| `01-explain.md` | What each routine does, in plain English, with line references and 5 open questions for an engineer |
| `02-rulebook.md` | The 14 conversion rules the agent followed, each with the reason |
| `03-evidence.md` | Per-routine evidence: line mapping, every GOTO and what replaced it, check results, coverage, differences |
| `oracle/routines.f` | The original routines, copied verbatim (lines 196-478), built as `libtca.so` |
| `dotnet/` | `Tca.Calc` (the conversion), `Tca.Runner` (prints the same report), `Tca.Oracle.Tests` (checks against the live Fortran) |
| `whole_program.py` | Runs every case through both programs, compares text and values, measures coverage |
| `cases/` | 100 AI-generated cases (random sweep of typical spur gear inputs, seed 7) |
| `out/` | Machine-readable results of every check |

## Reproduce

```bash
bash scripts/setup.sh
cd ai-run/oracle && gfortran -std=legacy -O0 -fPIC -shared routines.f -o libtca.so && cd ..
cd dotnet && dotnet build -c Release && dotnet test Tca.Oracle.Tests && cd ../..
python3 ai-run/whole_program.py
```
