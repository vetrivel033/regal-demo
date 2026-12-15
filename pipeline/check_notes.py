"""Check out/notes.json: explanation notes for the Fortran source and their evidence.

Each note: {"routine", "start", "end", "text", "verified", "evidence": [{"type", "ref"}], "kind"}.
kind is "explanation" or "finding" (findings must be verified).

Evidence refs (every one must resolve against the files in the repository):
  source   "tca_program1.f:L<a>-L<b>"     lines exist in source/original/tca_program1.f
  coverage "<case_id>:L<line>=<count>"    out/coverage/<case_id>.json, complete:true, count equal
  case     "<case_id>:<key>"              Fortran result out/fortran/<case_id>.json: an outputs key,
                                          or exit_code / stderr; or cases/<case_id>.json: source_note,
                                          kind, inputs.<name>
           "csharp:<case_id>:<key>"       C# result out/csharp/<case_id>.json: outputs key, exit_code, stderr
  mapping  "tca_program1.f:L<a>-L<b>"     an out/mapping.json entry whose Fortran range contains a..b

verified:true needs a source ref overlapping the note's lines plus at least one coverage or case ref.
Every number in a note's text must appear in its evidence (resolved values, cited lines and their text).

Usage: python3 -m pipeline.check_notes out/notes.json   -> prints OK, or the reasons and exits 1.
"""
import json
import re
import sys
from pathlib import Path

from pipeline import paths

SOURCE_NAME = "tca_program1.f"
MAX_WORDS = 60
KINDS = {"explanation", "finding"}
TYPES = {"source", "coverage", "case", "mapping"}
KEYS = {"routine", "start", "end", "text", "verified", "evidence", "kind"}
RANGE_RE = re.compile(r"^tca_program1\.f:L(\d+)-L(\d+)$")
COV_RE = re.compile(r"^([A-Za-z0-9_]+):L(\d+)=(\d+)$")
TEXT_NUM_RE = re.compile(r"(?<![A-Za-z0-9_.])\d+(?:\.\d+)?")
ANY_NUM_RE = re.compile(r"\d+(?:\.\d+)?")


def _load_dir(d: Path) -> dict:
    return {p.stem: json.loads(p.read_text()) for p in sorted(d.glob("*.json"))} if d.exists() else {}


def load_context(root: Path = paths.ROOT) -> dict:
    return {
        "source": (root / "source" / "original" / SOURCE_NAME).read_text().split("\n"),
        "routines": {r["name"]: r for r in json.loads((root / "out" / "flow.json").read_text())["routines"]},
        "coverage": _load_dir(root / "out" / "coverage"),
        "fortran": _load_dir(root / "out" / "fortran"),
        "csharp": _load_dir(root / "out" / "csharp"),
        "cases": _load_dir(root / "cases"),
        "mapping": json.loads((root / "out" / "mapping.json").read_text()),
    }


def executable_lines(ctx: dict) -> set:
    """Every line that gcov reports as executable in any case."""
    return {int(line) for cov in ctx["coverage"].values() for line in cov["lines"]}


def _nlines(ctx):
    n = len(ctx["source"])
    return n - 1 if ctx["source"] and ctx["source"][-1] == "" else n


def _source_text(ctx, a, b):
    nums = " ".join(str(i) for i in range(a, b + 1))
    return nums + "\n" + "\n".join(ctx["source"][a - 1:b])


def _resolve_range(ref, ctx):
    m = RANGE_RE.match(ref)
    if not m:
        return None, f"bad format (want {SOURCE_NAME}:L<a>-L<b>)"
    a, b = int(m.group(1)), int(m.group(2))
    if not 1 <= a <= b <= _nlines(ctx):
        return None, f"lines {a}-{b} not in {SOURCE_NAME} (1-{_nlines(ctx)})"
    return (a, b), None


def _resolve_case(ref, ctx):
    parts = ref.split(":")
    if len(parts) == 3 and parts[0] == "csharp":
        side, case_id, key = "csharp", parts[1], parts[2]
    elif len(parts) == 2:
        side, case_id, key = "fortran", parts[0], parts[1]
    else:
        return None, "bad format (want <case_id>:<key> or csharp:<case_id>:<key>)"
    result = ctx[side].get(case_id)
    if result is None:
        return None, f"no {side} result for case {case_id}"
    if key in result.get("outputs", {}):
        value = result["outputs"][key]
    elif key in ("exit_code", "stderr"):
        value = result[key]
    elif side == "fortran" and case_id in ctx["cases"]:
        case = ctx["cases"][case_id]
        if key in ("source_note", "kind") and key in case:
            value = case[key]
        elif key.startswith("inputs.") and key[7:] in case.get("inputs", {}):
            value = case["inputs"][key[7:]]
        else:
            return None, f"key {key} not in case {case_id}"
    else:
        return None, f"key {key} not in {side} result for {case_id}"
    return f"{case_id} {key} {value}", None


def resolve(ev: dict, ctx: dict):
    """Return (corpus_text, None) when the ref resolves, else (None, reason)."""
    typ, ref = ev.get("type"), ev.get("ref", "")
    if typ not in TYPES:
        return None, f"unknown evidence type {typ!r}"
    if typ == "source":
        rng, err = _resolve_range(ref, ctx)
        return (None, err) if err else (_source_text(ctx, *rng), None)
    if typ == "mapping":
        rng, err = _resolve_range(ref, ctx)
        if err:
            return None, err
        for e in ctx["mapping"]:
            f = e["fortran"]
            if f["start"] <= rng[0] and rng[1] <= f["end"]:
                c = e["csharp"]
                return f"{f['start']} {f['end']} {c['member']} {c['file']} {e.get('note', '')}", None
        return None, f"no mapping entry contains lines {rng[0]}-{rng[1]}"
    if typ == "coverage":
        m = COV_RE.match(ref)
        if not m:
            return None, "bad format (want <case_id>:L<line>=<count>)"
        case_id, line, count = m.group(1), m.group(2), int(m.group(3))
        cov = ctx["coverage"].get(case_id)
        if cov is None:
            return None, f"no coverage file for case {case_id}"
        if not cov.get("complete"):
            return None, f"coverage for {case_id} is not complete (complete:false is not evidence)"
        if line not in cov["lines"]:
            return None, f"line {line} is not executable in coverage (count absent)"
        if cov["lines"][line] != count:
            return None, f"count mismatch: file has L{line}={cov['lines'][line]}, ref says {count}"
        return f"{case_id} {line} {count}", None
    return _resolve_case(ref, ctx)


def _floats(text):
    return {float(t) for t in ANY_NUM_RE.findall(text)}


def note_errors(n: dict, ctx: dict) -> list:
    where = f"{n.get('routine')} L{n.get('start')}-L{n.get('end')}"
    errs = []
    extra = set(n) - KEYS
    if extra:
        errs.append(f"{where}: unknown fields {sorted(extra)}")
    if n.get("kind", "explanation") not in KINDS:
        errs.append(f"{where}: kind must be one of {sorted(KINDS)}")
    if not isinstance(n.get("verified"), bool):
        errs.append(f"{where}: verified must be true or false")
    routine = ctx["routines"].get(n.get("routine"))
    start, end = n.get("start"), n.get("end")
    if routine is None:
        errs.append(f"{where}: unknown routine {n.get('routine')!r}")
    if not isinstance(start, int) or not isinstance(end, int) or start > end:
        errs.append(f"{where}: start/end must be integers with start <= end")
        return errs
    if routine and not (routine["start"] <= start and end <= routine["end"]):
        errs.append(f"{where}: lines outside routine {routine['name']} "
                    f"(L{routine['start']}-L{routine['end']})")

    text = n.get("text", "")
    if not text.strip():
        errs.append(f"{where}: text is empty")
    if len(text.split()) > MAX_WORDS:
        errs.append(f"{where}: text has {len(text.split())} words (max {MAX_WORDS})")
    if "regal" in text.lower():
        errs.append(f"{where}: text must not mention Regal")

    corpus = [_source_text(ctx, max(1, start), min(end, _nlines(ctx)))]
    has_source = has_exec = False
    for ev in n.get("evidence", []):
        found, why = resolve(ev, ctx)
        if why:
            errs.append(f"{where}: unresolved {ev.get('type')} ref {ev.get('ref')!r}: {why}"
                        if ev.get("type") in TYPES else f"{where}: {why}")
            continue
        corpus.append(found)
        if ev["type"] == "source":
            a, b = _resolve_range(ev["ref"], ctx)[0]
            if a <= end and start <= b:
                has_source = True
        elif ev["type"] in ("coverage", "case"):
            has_exec = True

    if n.get("verified") is True:
        if not n.get("evidence"):
            errs.append(f"{where}: verified note has no evidence")
        else:
            if not has_source:
                errs.append(f"{where}: verified note needs a source ref that overlaps its lines")
            if not has_exec:
                errs.append(f"{where}: verified note needs an execution ref (coverage or case)")
    if n.get("kind") == "finding" and n.get("verified") is not True:
        errs.append(f"{where}: a finding must be verified")

    known = _floats("\n".join(corpus))
    for tok in TEXT_NUM_RE.findall(text):
        if float(tok) not in known:
            errs.append(f"{where}: number {tok} in text is not in the note's evidence")
    return errs


def collection_errors(notes: list, ctx: dict) -> list:
    errs = []
    names = {n.get("routine") for n in notes}
    for name in ctx["routines"]:
        if name not in names:
            errs.append(f"routine {name} has no note")
    covered = set()
    for n in notes:
        if isinstance(n.get("start"), int) and isinstance(n.get("end"), int):
            covered.update(range(n["start"], n["end"] + 1))
    missing = sorted(executable_lines(ctx) - covered)
    if missing:
        errs.append(f"executable lines not covered by any note: {missing}")
    return errs


def check_notes(notes: list, ctx: dict) -> list:
    if not isinstance(notes, list):
        return ["notes file must hold a JSON list"]
    errs = []
    for n in notes:
        errs.extend(note_errors(n, ctx))
    return errs + collection_errors(notes, ctx)


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    path = Path(argv[0]) if argv else paths.ROOT / "out" / "notes.json"
    try:
        notes = json.loads(path.read_text())
    except (OSError, ValueError) as e:
        print(f"cannot read {path}: {e}")
        return 1
    errs = check_notes(notes, load_context())
    if errs:
        print("\n".join(errs))
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
