#!/usr/bin/env bash
# Copies the pipeline-generated evidence files into site/src/data/ so the static
# site can be built without Python, gfortran or .NET. Run after the pipeline.
# The site reads ONLY these files; it contains no hand-typed result numbers.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$ROOT/site/src/data"
rm -rf "$DEST"
mkdir -p "$DEST/coverage" "$DEST/fortran" "$DEST/csharp" "$DEST/cases" "$DEST/source" "$DEST/csharp_src"

cp "$ROOT/out/flow.json" "$ROOT/out/mapping.json" "$ROOT/out/validation.json" "$ROOT/out/notes.json" "$DEST/"
cp "$ROOT"/out/coverage/*.json "$DEST/coverage/"
cp "$ROOT"/out/fortran/*.json "$DEST/fortran/"
cp "$ROOT"/out/csharp/*.json "$DEST/csharp/"
cp "$ROOT"/cases/*.json "$DEST/cases/"
cp "$ROOT/pipeline/tolerances.json" "$DEST/tolerances.json"
cp "$ROOT/source/original/tca_program1.f" "$ROOT/source/PROVENANCE.md" "$ROOT/source/TRANSCRIPTION_LOG.md" "$DEST/source/"

# Every C# file the mapping points at, plus the rest of Legacy.Calc.
python3 - "$ROOT" "$DEST" <<'PY'
import json, shutil, sys, pathlib
root, dest = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
files = {m["csharp"]["file"] for m in json.loads((root / "out/mapping.json").read_text())}
files |= {str(p.relative_to(root)) for p in (root / "dotnet/Legacy.Calc").glob("*.cs")}
for f in sorted(files):
    target = dest / "csharp_src" / f.replace("/", "__")
    shutil.copyfile(root / f, target)
print(f"copied {len(files)} C# files")
PY
echo "exported to $DEST"
