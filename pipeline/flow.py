"""Control-flow extraction for fixed-form Fortran 77.

Fixed-form rules: columns 1-5 label, column 6 continuation, 'C'/'c'/'*' in column 1
comment. Blanks are insignificant, so statements are blank-stripped and upper-cased
before matching. Edge kinds: goto, computed_goto, arith_if, do_end, assigned_goto.
"""
import json
import re
import sys
from pathlib import Path

from pipeline import paths

_UNIT = re.compile(r"^(?:PROGRAM|SUBROUTINE|BLOCKDATA|(?:[A-Z]+(?:\*\d+)?)?FUNCTION)([A-Z][A-Z0-9_]*)")
_DO = re.compile(r"^DO(\d+),?[A-Z][A-Z0-9_]*=")
_CALL = re.compile(r"^CALL([A-Z][A-Z0-9_]*)")
_ASSIGN_GOTO = re.compile(r"^GOTO[A-Z][A-Z0-9_]*,?\(([\d,]+)\)$")
_COMPUTED = re.compile(r"^GOTO\(([\d,]+)\),?[A-Z0-9_+\-*()]+$")
_PLAIN = re.compile(r"^GOTO(\d+)$")
_ARITH = re.compile(r"^(\d+),(\d+),(\d+)$")


def _strip_strings(s: str) -> str:
    return re.sub(r"'(?:[^']|'')*'", "''", s)


def logical_statements(text: str):
    """Yield (first_line, label_or_None, statement_upper_blankless), joining continuations."""
    cur = None
    for n, raw in enumerate(text.split("\n"), 1):
        raw = raw.rstrip("\r")
        if not raw.strip() or raw[:1] in ("C", "c", "*", "!"):
            continue
        field = raw[:5]
        body = raw[6:72] if len(raw) > 6 else ""
        if len(raw) > 5 and raw[5] not in (" ", "0"):
            if cur is not None:
                cur[2] += body
            continue
        if cur is not None:
            yield tuple(cur)
        label = int(field) if field.strip().isdigit() else None
        cur = [n, label, body]
    if cur is not None:
        yield tuple(cur)


def _norm(stmt: str) -> str:
    return re.sub(r"\s+", "", _strip_strings(stmt)).upper()


def _split_if(s: str):
    """For 'IF(cond)rest' return rest, else None."""
    if not s.startswith("IF("):
        return None
    depth = 0
    for i in range(2, len(s)):
        if s[i] == "(":
            depth += 1
        elif s[i] == ")":
            depth -= 1
            if depth == 0:
                return s[i + 1:]
    return None


def _scan(line, s, edges, calls):
    rest = _split_if(s)
    if rest is not None:
        if _ARITH.match(rest):
            for t in _ARITH.match(rest).groups():
                edges.append({"from_line": line, "to_label": int(t), "kind": "arith_if"})
            return
        if rest.startswith("THEN") or rest == "":
            return
        s = rest  # logical IF: scan the consequent statement
    if (m := _PLAIN.match(s)):
        edges.append({"from_line": line, "to_label": int(m.group(1)), "kind": "goto"})
    elif (m := _COMPUTED.match(s)):
        for t in m.group(1).split(","):
            edges.append({"from_line": line, "to_label": int(t), "kind": "computed_goto"})
    elif (m := _ASSIGN_GOTO.match(s)):
        for t in m.group(1).split(","):
            edges.append({"from_line": line, "to_label": int(t), "kind": "assigned_goto"})
    elif (m := _DO.match(s)):
        edges.append({"from_line": line, "to_label": int(m.group(1)), "kind": "do_end"})
    elif (m := _CALL.match(s)):
        calls.append({"name": m.group(1), "line": line})


def build_flow(path: Path) -> dict:
    stmts = list(logical_statements(Path(path).read_text()))
    routines, cur = [], None

    def new(name, start):
        return {"name": name, "start": start, "end": start, "labels": {}, "edges": [], "calls": []}

    for line, label, raw in stmts:
        s = _norm(raw)
        if not s:
            continue
        m = _UNIT.match(s)
        if m and "=" not in s.split("(")[0]:
            if cur is not None:
                routines.append(cur)
            cur = new(m.group(1), line)
        elif cur is None:
            cur = new("MAIN", line)
        cur["end"] = line
        if label is not None and str(label) not in cur["labels"]:
            cur["labels"][str(label)] = line
        _scan(line, s, cur["edges"], cur["calls"])
        if s == "END":
            routines.append(cur)
            cur = None
    if cur is not None:
        routines.append(cur)
    return {"routines": routines}


def write_flow(src: Path = None, out: Path = None) -> dict:
    flow = build_flow(src or paths.ORIGINAL_SOURCE)
    out = Path(out) if out else paths.OUT_FLOW
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(flow, indent=2) + "\n")
    return flow


if __name__ == "__main__":
    f = write_flow(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
    for r in f["routines"]:
        print(f"{r['name']:8s} lines {r['start']}-{r['end']} edges={len(r['edges'])} calls={len(r['calls'])}")
