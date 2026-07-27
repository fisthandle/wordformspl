#!/usr/bin/env python3
"""Verify the published wordforms ZIP without touching the ignored source file."""

from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path


LINE_RE = re.compile(r"^\S+ > \S+$")
POLISH_LETTERS = set("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ")


def main(archive_path: str) -> int:
    archive = Path(archive_path)
    if not archive.is_file():
        print(f"missing archive: {archive}", file=sys.stderr)
        return 1

    try:
        with zipfile.ZipFile(archive) as zipped:
            names = zipped.namelist()
            if names != ["pl_wordforms.txt"]:
                print(f"unexpected archive members: {names!r}", file=sys.stderr)
                return 1
            info = zipped.getinfo("pl_wordforms.txt")
            if info.file_size <= 0:
                print("published wordforms file is empty", file=sys.stderr)
                return 1
            count = 0
            polish = False
            with zipped.open(info) as stream:
                for raw_line in stream:
                    try:
                        line = raw_line.decode("utf-8").rstrip("\r\n")
                    except UnicodeDecodeError as exc:
                        print(f"invalid UTF-8 at line {count + 1}: {exc}", file=sys.stderr)
                        return 1
                    if not LINE_RE.fullmatch(line):
                        print(f"invalid mapping at line {count + 1}: {line!r}", file=sys.stderr)
                        return 1
                    polish = polish or bool(POLISH_LETTERS.intersection(line))
                    count += 1
    except (OSError, zipfile.BadZipFile, KeyError) as exc:
        print(f"cannot verify {archive}: {exc}", file=sys.stderr)
        return 1

    if count < 1000:
        print(f"wordforms artifact unexpectedly small: {count} mappings", file=sys.stderr)
        return 1
    if not polish:
        print("wordforms artifact has no Polish diacritics", file=sys.stderr)
        return 1
    print(f"Wordforms artifact: OK ({count} UTF-8 mappings, source left untouched)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) == 2 else "pl_wordforms.zip"))
