#!/usr/bin/env python3
"""Verify the published wordforms ZIP without touching the ignored source file."""

from __future__ import annotations

import argparse
import re
import sys
import zipfile
import zlib
from pathlib import Path


# A token has no whitespace, control characters or ">"; a source form starting
# with "#" would be read as a comment.
TOKEN = r"[^\s>\x00-\x1f\x7f]+"
LINE_RE = re.compile(rf"(?!#)({TOKEN}) > {TOKEN}")
POLISH_LETTERS = "ąćęłńóśźż"


def check(archive: Path) -> int:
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
            missing_polish = set(POLISH_LETTERS)
            # Encoded keys keep the set of ~3.6M source forms near 330 MB.
            sources: set[bytes] = set()
            with zipped.open(info) as stream:
                for raw_line in stream:
                    try:
                        line = raw_line.decode("utf-8")
                    except UnicodeDecodeError as exc:
                        print(f"invalid UTF-8 at line {count + 1}: {exc}", file=sys.stderr)
                        return 1
                    # Strip one line ending only, so a stray "\r" fails the token check.
                    if line.endswith("\r\n"):
                        line = line[:-2]
                    elif line.endswith("\n"):
                        line = line[:-1]
                    match = LINE_RE.fullmatch(line)
                    if not match:
                        print(f"invalid mapping at line {count + 1}: {line!r}", file=sys.stderr)
                        return 1
                    # README's charset_table preserves Polish diacritics and folds case.
                    source = match[1].lower().encode("utf-8")
                    if source in sources:
                        print(f"duplicate source form at line {count + 1}: {line!r}", file=sys.stderr)
                        return 1
                    sources.add(source)
                    if missing_polish:
                        missing_polish.difference_update(line)
                    count += 1
    except (OSError, zipfile.BadZipFile, zlib.error, KeyError) as exc:
        print(f"cannot verify {archive}: {exc}", file=sys.stderr)
        return 1

    if count < 1000:
        print(f"wordforms artifact unexpectedly small: {count} mappings", file=sys.stderr)
        return 1
    if missing_polish:
        letters = "".join(sorted(missing_polish))
        print(f"wordforms artifact lacks Polish letters: {letters}", file=sys.stderr)
        return 1
    print(f"Wordforms artifact: OK ({count} UTF-8 mappings, source left untouched)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="?", default="pl_wordforms.zip")
    return check(Path(parser.parse_args().archive))


if __name__ == "__main__":
    raise SystemExit(main())
