#!/bin/bash
# Regenerate Polish wordforms from SJP.pl MySpell dictionary.
# Source: https://sjp.pl/slownik/en/
# Output: pl_wordforms.txt (Manticore/Sphinx wordforms format)

set -euo pipefail

DICT_URL="https://sjp.pl/slownik/ort/sjp-myspell-pl.zip"
WORK_DIR=$(mktemp -d)

cleanup() { rm -rf "$WORK_DIR"; }
trap cleanup EXIT

echo "Downloading SJP MySpell dictionary..."
curl -fsSL --connect-timeout 15 --max-time 300 -o "$WORK_DIR/sjp.zip" "$DICT_URL"

echo "Extracting..."
python3 - "$WORK_DIR/sjp.zip" "$WORK_DIR" << 'PYTHON'
import sys
import zipfile

with zipfile.ZipFile(sys.argv[1]) as archive:
    archive.extractall(sys.argv[2])
PYTHON

DIC=$(find "$WORK_DIR" -name '*.dic' -print -quit)
AFF=$(find "$WORK_DIR" -name '*.aff' -print -quit)

if [[ -z "$DIC" || -z "$AFF" ]]; then
    echo "Error: .dic or .aff not found in archive"
    exit 1
fi

echo "Generating wordforms with unmunch..."
if command -v unmunch &>/dev/null; then
    unmunch "$DIC" "$AFF" | sort -u > "$WORK_DIR/expanded.txt"
else
    echo "unmunch not found. Install hunspell-tools: apt install hunspell-tools"
    exit 1
fi

echo "Building wordforms file..."
python3 - "$DIC" "$WORK_DIR/expanded.txt" << 'PYTHON'
import os
import sys
from pathlib import Path

# Read base forms from .dic
bases = set()
with open(sys.argv[1], encoding='utf-8') as f:
    for line in f:
        word = line.strip().split('/')[0].lower()
        if word and not word[0].isdigit():
            bases.add(word)

# Read expanded forms and map to bases
# unmunch output: one word per line, we need to figure out which base it belongs to
# Simple heuristic: for each expanded word, find the longest matching base
expanded = {}
with open(sys.argv[2], encoding='utf-8') as f:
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

# Write wordforms atomically, so a failed run never truncates an existing candidate
tmp_path = Path(f"pl_wordforms.txt.{os.getpid()}.tmp")
try:
    with open(tmp_path, 'x', encoding='utf-8') as out:
        for form in sorted(expanded):
            out.write(f"{form} > {expanded[form]}\n")
    os.replace(tmp_path, 'pl_wordforms.txt')
except BaseException:
    tmp_path.unlink(missing_ok=True)
    raise

print(f"Generated {len(expanded)} wordforms")
PYTHON

echo "Done: $(wc -l < pl_wordforms.txt) wordforms in pl_wordforms.txt"
