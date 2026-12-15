import json

from pipeline import paths
from pipeline.build_mapping import build_mapping, executable_lines, uncovered

ROUTINES = {"MAIN": (23, 195), "FUNC": (197, 250), "NONLIN": (252, 288), "DECOMP": (292, 431), "SOLVE": (432, 478)}


def test_every_executable_fortran_line_is_mapped():
    entries = build_mapping()
    assert executable_lines(), "run python3 -m pipeline.coverage first"
    assert uncovered(entries) == []


def test_every_routine_has_entries_and_ranges_are_valid():
    entries = build_mapping()
    for name, (lo, hi) in ROUTINES.items():
        assert any(lo <= e["fortran"]["start"] <= hi for e in entries), name
    for e in entries:
        f, c = e["fortran"], e["csharp"]
        assert f["file"] == "source/original/tca_program1.f" and 1 <= f["start"] <= f["end"] <= 478
        n = len((paths.ROOT / c["file"]).read_text().split("\n"))
        assert 1 <= c["start"] <= c["end"] <= n, e
        assert c["member"]
        assert set(e) <= {"fortran", "csharp", "note"}


def test_written_mapping_is_current():
    assert json.loads(paths.OUT_MAPPING.read_text()) == build_mapping()


def test_precision_notes_present():
    notes = " ".join(e.get("note", "") for e in build_mapping())
    assert "REAL*4" in notes and "FLOAT" in notes and "'2.'" in notes
