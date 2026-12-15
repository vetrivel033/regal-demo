import json
import re
from pathlib import Path

from pipeline import paths
from pipeline.flow import build_flow

FIX = Path(__file__).parent / "fixtures"


def routine(flow, name):
    return next(r for r in flow["routines"] if r["name"] == name)


def edges(r, kind):
    return [e for e in r["edges"] if e["kind"] == kind]


def test_plain_goto_edge():
    r = routine(build_flow(FIX / "flow_plain_goto.f"), "PLAIN")
    got = sorted((e["from_line"], e["to_label"]) for e in edges(r, "goto"))
    assert got == [(4, 20), (6, 30), (7, 10)]
    assert r["labels"] == {"10": 5, "20": 7, "30": 8}
    assert r["calls"] == [{"name": "OTHER", "line": 8}]


def test_computed_goto_has_all_targets():
    r = routine(build_flow(FIX / "flow_computed_goto.f"), "CGT")
    got = sorted((e["from_line"], e["to_label"]) for e in edges(r, "computed_goto"))
    assert got == [(2, 10), (2, 20), (2, 30)]


def test_arith_if_has_three_targets():
    r = routine(build_flow(FIX / "flow_arith_if.f"), "AIF")
    got = sorted((e["from_line"], e["to_label"]) for e in edges(r, "arith_if"))
    assert got == [(2, 10), (2, 20), (2, 30)]


def test_shared_do_label():
    r = routine(build_flow(FIX / "flow_shared_do.f"), "SDO")
    got = sorted((e["from_line"], e["to_label"]) for e in edges(r, "do_end"))
    assert got == [(3, 100), (4, 100)]


def test_assigned_goto_targets():
    r = routine(build_flow(FIX / "flow_assigned_goto.f"), "AGT")
    got = sorted((e["from_line"], e["to_label"]) for e in edges(r, "assigned_goto"))
    assert got == [(3, 10), (3, 20)]


def test_continuation_and_comments():
    f = build_flow(FIX / "flow_continuation.f")
    assert [r["name"] for r in f["routines"]] == ["CONT", "SECOND"]
    r = f["routines"][0]
    assert [(e["from_line"], e["to_label"], e["kind"]) for e in r["edges"]] == [(6, 40, "goto")]
    assert (r["start"], r["end"]) == (3, 9)


def test_real_source_goto_count_matches_manual_grep():
    flow = build_flow(paths.ORIGINAL_SOURCE)
    assert [r["name"] for r in flow["routines"]] == ["MAIN", "FUNC", "NONLIN", "DECOMP", "SOLVE"]
    manual = 0
    for line in paths.ORIGINAL_SOURCE.read_text().splitlines():
        if line[:1] in "Cc*" or not line.strip():
            continue
        manual += len(re.findall(r"GO\s*TO", line[6:], re.I))
    n = sum(len(edges(r, "goto")) for r in flow["routines"])
    assert n == manual == 12
    assert not any(edges(r, "computed_goto") or edges(r, "arith_if") for r in flow["routines"])
    # every edge target label exists in its routine
    for r in flow["routines"]:
        for e in r["edges"]:
            assert str(e["to_label"]) in r["labels"], (r["name"], e)
