"""Parse the text that NASA CR-4135 Program I (tca_program1.f) writes to unit 6.

Returns a flat dict[str, float | str]. Non-finite values become "NaN", "Inf",
"-Inf"; Fortran overflow fields (*****) become "OVERFLOW".

Key scheme (see pipeline/README.md): the program prints one block per
misalignment angle; block n (0-based) uses prefix "g<n>.".
  g<n>.misalignment_arcmin, g<n>.max_kinematic_error_s,
  g<n>.range_lo_deg, g<n>.range_hi_deg, g<n>.working_range_found (1.0/0.0),
  g<n>.ke[<fee1>], .fee2[<fee1>], .rp[<fee1>], .rg[<fee1>]  (table rows)
  g<n>.angle[<range_lo>]  (working-range rows)
  g<n>.unparsed_rows  non-blank table/range lines that could not be parsed
  g<n>.duplicate_keys table/range rows whose key was already seen (overwrote a value)
Generic "NAME = value" lines are returned as NAME: value.
"""
import re

_NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[EeDd][-+]?\d+)?"
_TOKEN = rf"(?:{_NUM}|[-+]?(?:NaN|Infinity|Inf)|\*+)"
_TOKEN_RE = re.compile(rf"(?i)^{_TOKEN}$")


def _value(tok: str):
    t = tok.strip()
    if set(t) == {"*"}:
        return "OVERFLOW"
    low = t.lower()
    if low.endswith("nan"):
        return "NaN"
    if low.endswith("inf") or low.endswith("infinity"):
        return "-Inf" if low.startswith("-") else "Inf"
    return float(t.replace("D", "E").replace("d", "e"))


def _is_token(tok: str) -> bool:
    return bool(_TOKEN_RE.match(tok))


def _fixed(line: str, width: int):
    """Split a line of Fortran Fw.d fields; None if it is not such a row."""
    if not line.strip() or len(line) % 1:
        return None
    body = line[1:] if line.startswith(" ") else line
    fields = [body[i:i + width] for i in range(0, len(body), width)]
    fields = [f for f in fields if f.strip()]
    toks = [f.strip() for f in fields]
    if len(toks) >= 2 and all(_is_token(t) for t in toks):
        return [_value(t) for t in toks]
    return None


_HDR = re.compile(r"(CROSSING|INTERSECTING) ANGLE=\s*(\S+)\s*\(M\)")
_RANGE = re.compile(r"WORKING RANGE FOR THE GEAR TOOTH:\s*(\S+?)----\s*(\S+)")
_MAXKE = re.compile(r"THE MAXIMUM KINEMATIC ERROR:\s*(\S+)\s*\(S\)")
_WROW = re.compile(r"^\s*\(\s*(\S+?)----\s*(\S+?)\):\s*(\S+)")
_NAMED = re.compile(rf"^\s*([A-Za-z_]\w*)\s*=\s*({_TOKEN})\s*$")


def _key_angle(v) -> str:
    return repr(float(v)) if not isinstance(v, str) else v


def parse_output(text: str) -> dict:
    out: dict = {}
    g = -1
    in_table = False
    in_range = False
    for line in text.splitlines():
        m = _HDR.search(line)
        if m:
            g += 1
            in_table = in_range = False
            p = f"g{g}."
            out[p + "misalignment_arcmin"] = _value(m.group(2))
            out[p + "working_range_found"] = 0.0
            out[p + "unparsed_rows"] = 0.0
            out[p + "duplicate_keys"] = 0.0
            continue
        if g < 0:
            m = _NAMED.match(line)
            if m:
                out[m.group(1)] = _value(m.group(2))
            continue
        p = f"g{g}."
        if "FEE1(D)" in line:
            in_table, in_range = True, False
            continue
        if "FIND THE WORKING RANGE" in line:
            in_table, in_range = False, True
            continue
        if "MESHING IS DISCONTINOUS" in line:
            in_table = in_range = False
            continue
        m = _RANGE.search(line)
        if m:
            out[p + "range_lo_deg"] = _value(m.group(1))
            out[p + "range_hi_deg"] = _value(m.group(2))
            out[p + "working_range_found"] = 1.0
            in_table = in_range = False
            continue
        m = _MAXKE.search(line)
        if m:
            out[p + "max_kinematic_error_s"] = _value(m.group(1))
            in_table = in_range = False
            continue
        if in_table:
            row = _fixed(line, 15)
            if row and len(row) == 5:
                k = _key_angle(row[0])
                if f"{p}ke[{k}]" in out:
                    out[p + "duplicate_keys"] += 1.0
                for name, v in zip(("fee2", "ke", "rp", "rg"), row[1:]):
                    out[f"{p}{name}[{k}]"] = v
            elif line.strip():
                out[p + "unparsed_rows"] += 1.0
            continue
        if in_range:
            m = _WROW.match(line)
            if m and _is_token(m.group(1)) and _is_token(m.group(3)):
                key = f"{p}angle[{_key_angle(_value(m.group(1)))}]"
                if key in out:
                    out[p + "duplicate_keys"] += 1.0
                out[key] = _value(m.group(3))
            elif line.strip():
                out[p + "unparsed_rows"] += 1.0
            continue
    return out
