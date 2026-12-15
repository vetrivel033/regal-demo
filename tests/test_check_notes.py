import json
import subprocess
import sys

from pipeline import paths
from pipeline.check_notes import (
    check_notes,
    collection_errors,
    executable_lines,
    load_context,
    note_errors,
)

CTX = load_context()


def note(**kw):
    base = {
        "routine": "SOLVE",
        "start": 476,
        "end": 477,
        "kind": "explanation",
        "text": "Divides by the first pivot and returns.",
        "verified": True,
        "evidence": [
            {"type": "source", "ref": "tca_program1.f:L476-L477"},
            {"type": "coverage", "ref": "anchor_intersecting_5min:L476=660"},
        ],
    }
    base.update(kw)
    return base


def errs(n):
    return note_errors(n, CTX)


def test_good_note_has_no_errors():
    assert errs(note()) == []


def test_verified_note_needs_evidence():
    assert any("evidence" in e for e in errs(note(evidence=[])))
    only_source = [{"type": "source", "ref": "tca_program1.f:L476-L477"}]
    assert any("execution" in e for e in errs(note(evidence=only_source)))
    only_cov = [{"type": "coverage", "ref": "anchor_intersecting_5min:L476=660"}]
    assert any("source" in e for e in errs(note(evidence=only_cov)))
    # the source ref must overlap the note's own lines
    far_source = [{"type": "source", "ref": "tca_program1.f:L456-L457"},
                  {"type": "coverage", "ref": "anchor_intersecting_5min:L476=660"}]
    assert any("overlap" in e for e in errs(note(evidence=far_source)))
    # unverified notes may carry no evidence
    assert errs(note(verified=False, evidence=[])) == []


def test_note_lines_inside_routine():
    assert any("outside" in e for e in errs(note(start=430, end=440)))
    assert any("outside" in e for e in errs(note(routine="FUNC", start=190, end=200,
                                                  evidence=[], verified=False)))
    assert any("start" in e for e in errs(note(start=477, end=476)))
    assert any("routine" in e for e in errs(note(routine="NOPE")))


def test_every_routine_has_a_note():
    notes = [note()]
    e = collection_errors(notes, CTX)
    for name in ("MAIN", "FUNC", "NONLIN", "DECOMP"):
        assert any(name in x and "no note" in x for x in e), name
    assert not any("SOLVE" in x and "no note" in x for x in e)


def test_notes_cover_all_executable_lines():
    lines = executable_lines(CTX)
    assert 425 in lines and 23 in lines and 102 in lines
    e = collection_errors([note()], CTX)
    assert any("not covered" in x and "425" in x for x in e)
    real = json.loads((paths.ROOT / "out" / "notes.json").read_text())
    covered = set()
    for n in real:
        covered.update(range(n["start"], n["end"] + 1))
    assert sorted(lines - covered) == []


def test_unresolved_source_ref():
    bad = [{"type": "source", "ref": "tca_program1.f:L476-L999"},
           {"type": "coverage", "ref": "anchor_intersecting_5min:L476=660"}]
    assert any("unresolved" in e for e in errs(note(evidence=bad)))
    bad = [{"type": "source", "ref": "other.f:L476-L477"},
           {"type": "coverage", "ref": "anchor_intersecting_5min:L476=660"}]
    assert any("unresolved" in e for e in errs(note(evidence=bad)))


def test_unresolved_coverage_ref():
    src = {"type": "source", "ref": "tca_program1.f:L476-L477"}
    for ref, why in [
        ("anchor_intersecting_5min:L476=661", "count"),
        ("anchor_intersecting_5min:L475=1", "count"),
        ("anchor_intersecting_5min:L470=5", "count"),
        ("anchor_intersecting_5min:L478=0", "not executable"),
        ("no_such_case:L476=660", "no coverage"),
        ("invalid_step_tiny:L476=0", "complete"),
        ("garbage", "format"),
    ]:
        e = errs(note(evidence=[src, {"type": "coverage", "ref": ref}]))
        assert any("unresolved" in x and why in x for x in e), (ref, e)


def test_unresolved_case_ref():
    src = {"type": "source", "ref": "tca_program1.f:L476-L477"}
    good = ["anchor_intersecting_5min:g1.max_kinematic_error_s",
            "invalid_step_tiny:exit_code",
            "anchor_crossed_5min:source_note",
            "anchor_crossed_5min:inputs.nmis",
            "csharp:invalid_step_tiny:exit_code",
            "csharp:invalid_step_tiny:stderr"]
    for ref in good:
        assert errs(note(evidence=[src, {"type": "case", "ref": ref}])) == [], ref
    for ref in ["anchor_intersecting_5min:g9.max_kinematic_error_s",
                "no_such_case:exit_code",
                "anchor_crossed_5min:inputs.nope",
                "csharp:no_such_case:exit_code",
                "nocolon"]:
        e = errs(note(evidence=[src, {"type": "case", "ref": ref}]))
        assert any("unresolved" in x for x in e), ref


def test_mapping_ref():
    src = {"type": "source", "ref": "tca_program1.f:L476-L477"}
    cov = {"type": "coverage", "ref": "anchor_intersecting_5min:L476=660"}
    ok = {"type": "mapping", "ref": "tca_program1.f:L476-L478"}
    assert errs(note(evidence=[src, cov, ok])) == []
    bad = {"type": "mapping", "ref": "tca_program1.f:L1-L5"}
    assert any("unresolved" in x for x in errs(note(evidence=[src, cov, bad])))
    weird = {"type": "telepathy", "ref": "x"}
    assert any("type" in x for x in errs(note(evidence=[src, cov, weird])))


def test_text_rules():
    long_text = " ".join(["word"] * 61)
    assert any("words" in e for e in errs(note(text=long_text)))
    assert any("Regal" in e for e in errs(note(text="Regal uses this.")))
    assert any("empty" in e for e in errs(note(text="  ")))


def test_numbers_in_text_come_from_evidence():
    # 660 is the coverage count cited; 476 is a cited line; both resolve
    assert errs(note(text="Line 476 ran 660 times in the anchor case.")) == []
    assert any("12345" in e for e in errs(note(text="Ran 12345 times.")))
    # an unverified note's numbers must still come from its evidence (or source lines)
    assert any("8.5" in e for e in errs(note(verified=False, text="Error is 8.5 s.")))


def test_kind_and_findings():
    assert any("kind" in e for e in errs(note(kind="opinion")))
    assert any("finding" in e for e in errs(note(kind="finding", verified=False)))
    assert errs(note(kind="finding")) == []


def test_repo_notes_pass_and_cli_prints_ok():
    real = json.loads((paths.ROOT / "out" / "notes.json").read_text())
    assert check_notes(real, CTX) == []
    r = subprocess.run([sys.executable, "-m", "pipeline.check_notes", "out/notes.json"],
                       cwd=paths.ROOT, capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == "OK", r.stdout + r.stderr


def test_cli_fails_with_reasons(tmp_path):
    p = tmp_path / "notes.json"
    p.write_text(json.dumps([note(evidence=[])]))
    r = subprocess.run([sys.executable, "-m", "pipeline.check_notes", str(p)],
                       cwd=paths.ROOT, capture_output=True, text=True)
    assert r.returncode != 0
    assert "evidence" in r.stdout and "no note" in r.stdout


def test_repo_notes_shape_and_findings():
    real = json.loads((paths.ROOT / "out" / "notes.json").read_text())
    assert 25 <= len(real) <= 45
    findings = [n for n in real if n["kind"] == "finding"]
    assert len(findings) >= 6 and all(n["verified"] for n in findings)
    lines_cited = {(n["start"], n["end"]) for n in findings}
    assert any(s <= 400 <= e for s, e in lines_cited)
    assert any(s <= 425 and 426 <= e for s, e in lines_cited)
    for n in real:
        assert set(n) <= {"routine", "start", "end", "text", "verified", "evidence", "kind"}


def test_never_executed_lines_are_explained_by_a_finding():
    complete = [c for c in CTX["coverage"].values() if c["complete"]]
    never = sorted(line for line in executable_lines(CTX)
                   if all(c["lines"].get(str(line), 0) == 0 for c in complete))
    assert never == [425, 426]
    real = json.loads((paths.ROOT / "out" / "notes.json").read_text())
    for line in never:
        assert any(n["kind"] == "finding" and n["start"] <= line <= n["end"] for n in real), line
