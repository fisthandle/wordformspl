"""Tests for tools/check_artifact.py, run through its command line."""

from __future__ import annotations

import re
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

CHECKER = Path(__file__).resolve().parent.parent / "tools" / "check_artifact.py"
MEMBER = "pl_wordforms.txt"
# Line 1 carries all nine Polish letters; the rest reach the minimum count.
VALID_LINES = ["zażółćgęśląjaźń > x"] + [f"forma{i} > lemat{i}" for i in range(1000)]


class CheckArtifactTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def write_zip(self, lines: list[str], member: str = MEMBER) -> Path:
        return self.write_zip_bytes("".join(f"{line}\n" for line in lines).encode("utf-8"), member)

    def write_zip_bytes(self, data: bytes, member: str = MEMBER) -> Path:
        path = self.dir / "pl_wordforms.zip"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zipped:
            zipped.writestr(member, data)
        return path

    def run_checker(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(CHECKER), *args],
            cwd=self.dir,
            capture_output=True,
            text=True,
        )

    def assert_rejected(self, path: Path, message: str) -> None:
        result = self.run_checker(str(path))
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(message, result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_valid_archive(self) -> None:
        result = self.run_checker(str(self.write_zip(VALID_LINES)))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("OK (1001 UTF-8 mappings", result.stdout)

    def test_defaults_to_published_archive_name(self) -> None:
        self.write_zip(VALID_LINES)
        self.assertEqual(self.run_checker().returncode, 0)

    def test_rejects_unknown_flags_and_extra_arguments(self) -> None:
        path = str(self.write_zip(VALID_LINES))
        for args in (["--bad-flag", "/nonexistent.zip"], ["--bad-flag"], [path, path]):
            with self.subTest(args=args):
                result = self.run_checker(*args)
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertIn("usage:", result.stderr)

    def test_rejects_missing_archive(self) -> None:
        self.assert_rejected(self.dir / "absent.zip", "missing archive")

    def test_rejects_file_that_is_not_a_zip(self) -> None:
        path = self.dir / "pl_wordforms.zip"
        path.write_bytes(b"not a zip")
        self.assert_rejected(path, "cannot verify")

    def test_rejects_corrupt_deflate_stream(self) -> None:
        path = self.write_zip(VALID_LINES)
        raw = bytearray(path.read_bytes())
        name_len, extra_len = struct.unpack_from("<HH", raw, 26)
        data_start = 30 + name_len + extra_len
        raw[data_start : data_start + 2] = b"\xff\xff"
        path.write_bytes(raw)
        self.assert_rejected(path, "cannot verify")

    def test_rejects_unexpected_member(self) -> None:
        self.assert_rejected(self.write_zip(VALID_LINES, member="other.txt"), "unexpected archive members")

    def test_rejects_invalid_utf8(self) -> None:
        data = "\n".join(VALID_LINES).encode("utf-8") + "\nżółw > żółw\n".encode("iso-8859-2")
        self.assert_rejected(self.write_zip_bytes(data), "invalid UTF-8 at line 1002")

    def test_rejects_malformed_mappings(self) -> None:
        bad_lines = [
            "a\x00b > c",
            "a > b\x7fc",
            "a\x1bb > c",
            "a b > c",
            "#komentarz > c",
            "a>b > c",
            "a > b>c",
            "a > b > c",
            "a  > c",
            "a > b c",
            "a >c",
            " > c",
            "a > ",
            "",
        ]
        for bad in bad_lines:
            with self.subTest(line=bad):
                path = self.write_zip([VALID_LINES[0], bad, *VALID_LINES[1:]])
                self.assert_rejected(path, "invalid mapping at line 2")

    def test_accepts_crlf_line_endings(self) -> None:
        data = "".join(f"{line}\r\n" for line in VALID_LINES).encode("utf-8")
        result = self.run_checker(str(self.write_zip_bytes(data)))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_stray_carriage_return(self) -> None:
        rest = "".join(f"{line}\n" for line in VALID_LINES[1:])
        for ending in ("\r\r\n", "\r\r\r\n"):
            with self.subTest(ending=ending):
                data = f"{VALID_LINES[0]}{ending}{rest}".encode("utf-8")
                self.assert_rejected(self.write_zip_bytes(data), "invalid mapping at line 1")
        # A lone "\r" is not a line ending, even on a last line without "\n".
        data = f"{rest}{VALID_LINES[0]}\r".encode("utf-8")
        self.assert_rejected(self.write_zip_bytes(data), "invalid mapping at line 1001")

    def test_accepts_hash_inside_token(self) -> None:
        result = self.run_checker(str(self.write_zip([*VALID_LINES, "c#owy > c#"])))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_duplicate_source_form(self) -> None:
        path = self.write_zip([*VALID_LINES, "forma7 > inny"])
        self.assert_rejected(path, "duplicate source form at line 1002")

    def test_readme_preserves_polish_letters_after_non_cjk(self) -> None:
        readme = (CHECKER.parent.parent / "README.md").read_text(encoding="utf-8")
        table = re.search(r"charset_table='([^']+)'", readme)[1]
        rules = [rule.strip() for rule in table.split(",")]
        self.assertEqual(rules[0], "non_cjk")
        expected = []
        for letter in "ąćęłńóśźż":
            lower = f"U+{ord(letter):04X}"
            expected.extend([lower, f"U+{ord(letter.upper()):04X}->{lower}"])
        self.assertCountEqual(rules[1:], expected)

    def test_preserves_distinct_polish_lemmas(self) -> None:
        pairs = ["paczki > paczka", "pączki > pączek", "kupie > kupa", "kupię > kupić"]
        result = self.run_checker(str(self.write_zip([*VALID_LINES, *pairs])))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_conflicting_sources_after_case_mapping(self) -> None:
        for source in ("paczki", "pączki", "kupię", "ąćęłńóśźż"):
            with self.subTest(source=source):
                path = self.write_zip([*VALID_LINES, f"{source} > jeden", f"{source.upper()} > dwa"])
                self.assert_rejected(path, "duplicate source form at line 1003")

    def test_rejects_incomplete_polish_alphabet(self) -> None:
        path = self.write_zip(["zażółćgęśląja > x", *VALID_LINES[1:]])
        self.assert_rejected(path, "lacks Polish letters: ńź")

    def test_rejects_too_few_mappings(self) -> None:
        self.assert_rejected(self.write_zip(VALID_LINES[:999]), "unexpectedly small: 999 mappings")


if __name__ == "__main__":
    unittest.main()
