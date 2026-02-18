#!/bin/bash
# Regenerate Polish wordforms from SJP.pl MySpell dictionary.
# Source: https://sjp.pl/slownik/en/
# Output: pl_wordforms.txt (Manticore/Sphinx wordforms format)

set -eu

DICT_URL="https://sjp.pl/slownik/ort/sjp-myspell-pl.zip"
WORK_DIR=$(mktemp -d)

cleanup() { rm -rf "$WORK_DIR"; }
trap cleanup EXIT

echo "Downloading SJP MySpell dictionary..."
curl -sL -o "$WORK_DIR/sjp.zip" "$DICT_URL"

echo "Extracting..."
python3 -c "import zipfile; zipfile.ZipFile('$WORK_DIR/sjp.zip').extractall('$WORK_DIR')"

DIC=$(find "$WORK_DIR" -name '*.dic' | head -1)
AFF=$(find "$WORK_DIR" -name '*.aff' | head -1)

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
import sys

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
            for length in range(len(word), 1, -1):
                prefix = word[:length]
                if prefix in bases:
                    best = prefix
                    break
            if best and best != word:
                expanded[word] = best

# Write wordforms
with open('pl_wordforms.txt', 'w', encoding='utf-8') as out:
    for form in sorted(expanded):
        out.write(f"{form} > {expanded[form]}\n")

print(f"Generated {len(expanded)} wordforms")
PYTHON

echo "Done: $(wc -l < pl_wordforms.txt) wordforms in pl_wordforms.txt"
