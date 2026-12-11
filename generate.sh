#!/bin/bash
# Regenerate Polish wordforms from SJP.pl Hunspell dictionary.
# Source: https://sjp.pl/sl/ort/
# Output: pl_wordforms.txt (Manticore/Sphinx wordforms format)

set -euo pipefail

SJP_URL="https://sjp.pl/sl/ort/"
WORK_DIR=$(mktemp -d)

cleanup() { rm -rf "$WORK_DIR"; }
trap cleanup EXIT

download() {
    curl -fsSL --connect-timeout 15 --max-time 300 -o "$WORK_DIR/$1" "$2"
}

echo "Looking up the SJP Hunspell dictionary..."
download index.html "$SJP_URL"
link='href="(sjp-hunspell-pl-[0-9]{8}\.zip)"'
if [[ ! $(<"$WORK_DIR/index.html") =~ $link ]]; then
    echo "SJP Hunspell release link not found" >&2
    exit 1
fi
release=${BASH_REMATCH[1]}
download "$release" "$SJP_URL$release"

echo "Extracting..."
python3 - "$WORK_DIR/$release" << 'PYTHON'
import hashlib
import io
import sys
import zipfile
from pathlib import Path

release = Path(sys.argv[1])
print(f"{release.name} SHA-256: {hashlib.sha256(release.read_bytes()).hexdigest()}")
try:
    with zipfile.ZipFile(release) as outer:
        with zipfile.ZipFile(io.BytesIO(outer.read("pl_PL.zip"))) as inner:
            inner.extract("pl_PL.dic", release.parent)
            inner.extract("pl_PL.aff", release.parent)
except KeyError as exc:
    print(f"Error: .dic or .aff not found in archive: {exc}")
    sys.exit(1)

aff = (release.parent / "pl_PL.aff").read_bytes()
encodings = []
for line in aff.splitlines():
    fields = line.split(b"#", 1)[0].split()
    if fields and fields[0] == b"SET":
        encodings.append(b" ".join(fields[1:]).upper())
if len(encodings) != 1 or encodings[0] not in (b"ISO8859-2", b"ISO-8859-2", b"UTF-8"):
    sys.exit("Missing, ambiguous or unsupported SET in pl_PL.aff")
(release.parent / "encoding").write_bytes(encodings[0])
PYTHON

DIC="$WORK_DIR/pl_PL.dic"
AFF="$WORK_DIR/pl_PL.aff"
echo "Generating wordforms with unmunch..."
if command -v unmunch &>/dev/null; then
    unmunch "$DIC" "$AFF" | LC_ALL=C sort -u > "$WORK_DIR/expanded.txt"
else
    echo "unmunch not found. Install hunspell-tools: apt install hunspell-tools"
    exit 1
fi

echo "Building wordforms file..."
python3 - "$WORK_DIR" << 'PYTHON'
import os
import sys
import tempfile
from pathlib import Path

work = Path(sys.argv[1])
encoding = (work / "encoding").read_text(encoding="ascii")

# Read base forms from .dic
bases = set()
with (work / "pl_PL.dic").open(encoding=encoding) as f:
    for line in f:
        word = line.strip().split('/')[0].lower()
        if word and not word[0].isdigit():
            bases.add(word)

# Read expanded forms and map to bases
# unmunch output: one word per line, we need to figure out which base it belongs to
# Simple heuristic: for each expanded word, find the longest matching base
expanded = {}
with (work / "expanded.txt").open(encoding=encoding) as f:
    for line in f:
        word = line.strip().lower()
        if word and word not in bases:
            # Find best base: try progressively shorter prefixes
            best = None
            for length in range(len(word) - 1, 1, -1):
                prefix = word[:length]
                if prefix in bases:
                    best = prefix
                    break
            if best and best != word:
                expanded[word] = best

# Write wordforms atomically, so a failed run never truncates an existing candidate.
# mkstemp always creates a new file, so the cleanup below removes only our own.
fd, tmp_path = tempfile.mkstemp(prefix='pl_wordforms.txt.', suffix='.tmp', dir='.')
try:
    with open(fd, 'w', encoding='utf-8') as out:
        for form in sorted(expanded):
            out.write(f"{form} > {expanded[form]}\n")
        # mkstemp creates the file as 0600; the candidate follows the umask
        umask = os.umask(0)
        os.umask(umask)
        os.fchmod(fd, 0o666 & ~umask)
    os.replace(tmp_path, 'pl_wordforms.txt')
except BaseException:
    Path(tmp_path).unlink(missing_ok=True)
    raise

print(f"Generated {len(expanded)} wordforms")
PYTHON

echo "Done: $(wc -l < pl_wordforms.txt) wordforms in pl_wordforms.txt"
