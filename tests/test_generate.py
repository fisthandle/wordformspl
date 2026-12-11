"""Tests for generate.sh with curl and unmunch replaced by local mocks."""

from __future__ import annotations

import hashlib
import io
import os
import shlex
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

GENERATE = Path(__file__).resolve().parent.parent / "generate.sh"
CANDIDATE = "pl_wordforms.txt"
OLD_CANDIDATE = "stary > kandydat\n"
EXPECTED = "domkiem > dom\ndomy > dom\nkotem > kot\nkoty > kot\n"

MOCK_CURL = """#!/bin/sh
printf '%s\\n' "$@" >> "$MOCK_DIR/curl.args"
[ "${MOCK_CURL_EXIT:-0}" -eq 0 ] || exit "$MOCK_CURL_EXIT"
while [ "$#" -gt 1 ]; do
    if [ "$1" = -o ]; then output=$2; fi
    shift
done
case "$1" in
    https://sjp.pl/sl/ort/) cp "$MOCK_DIR/index.html" "$output" ;;
    https://sjp.pl/sl/ort/sjp-hunspell-pl-20300102.zip) cp "$MOCK_DIR/sjp.zip" "$output" ;;
    *) exit 22 ;;
esac
"""
MOCK_UNMUNCH = """#!/bin/sh
printf '%s\\n' dom domy domek domkiem kot koty kotem xyz
exit "${MOCK_UNMUNCH_EXIT:-0}"
"""
# exec keeps the PID, so each python3 run finds a foreign file named after itself.
MOCK_PYTHON = f"""#!/bin/sh
printf 'cudzy\\n' > "pl_wordforms.txt.$$.tmp"
exec {shlex.quote(sys.executable)} "$@"
"""


class GenerateTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.mock_dir = root / "mock"
        self.tmp_dir = root / "it's a tmp"
        self.work_dir = root / "work"
        for directory in (self.mock_dir, self.tmp_dir, self.work_dir):
            directory.mkdir()
        self.write_mock("curl", MOCK_CURL)
        self.write_mock("unmunch", MOCK_UNMUNCH)
        (self.mock_dir / "index.html").write_text(
            '<a href="sjp-ispell-pl-20300102.zip">ispell</a>\n'
            '<a href="sjp-hunspell-pl-20300102.zip">Hunspell</a>\n'
        )
        self.write_dictionary({"pl_PL.dic": "3\ndom/A\nkot/B\ndomek\n", "pl_PL.aff": "SET UTF-8\n"})

    def write_mock(self, name: str, script: str) -> None:
        mock = self.mock_dir / name
        mock.write_text(script)
        mock.chmod(0o755)

    def write_dictionary(self, members: dict[str, str | bytes]) -> None:
        inner = io.BytesIO()
        with zipfile.ZipFile(inner, "w") as zipped:
            for name, content in members.items():
                zipped.writestr(name, content)
        with zipfile.ZipFile(self.mock_dir / "sjp.zip", "w") as zipped:
            zipped.writestr("spell.txt", "SJP")
            zipped.writestr("pl_PL.zip", inner.getvalue())

    def run_generate(self, **env: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", str(GENERATE)],
            cwd=self.work_dir,
            env={
                **os.environ,
                "PATH": f"{self.mock_dir}{os.pathsep}{os.environ['PATH']}",
                "TMPDIR": str(self.tmp_dir),
                "MOCK_DIR": str(self.mock_dir),
                **env,
            },
            umask=0o022,
            capture_output=True,
            text=True,
        )

    def assert_failed_keeping_old_candidate(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual((self.work_dir / CANDIDATE).read_text(), OLD_CANDIDATE)
        self.assertEqual(os.listdir(self.work_dir), [CANDIDATE])

    def test_generates_candidate_with_quote_and_space_in_tmpdir(self) -> None:
        result = self.run_generate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.work_dir / CANDIDATE).read_text(encoding="utf-8"), EXPECTED)
        self.assertEqual(os.listdir(self.work_dir), [CANDIDATE])
        self.assertEqual(os.listdir(self.tmp_dir), [])

    def test_nested_hunspell_preserves_bytes_and_decodes_both_streams(self) -> None:
        dic = "2\nkot/A\nżółw/B\n".encode("iso-8859-2")
        aff = "SET ISO8859-2\n# żółw\n".encode("iso-8859-2")
        self.write_dictionary({"pl_PL.dic": dic, "pl_PL.aff": aff})
        (self.mock_dir / "expanded").write_bytes("żółwie\nkotów\n".encode("iso-8859-2"))
        self.write_mock("unmunch", """#!/bin/sh
set -e
cp "$1" "$MOCK_DIR/input.dic"
cp "$2" "$MOCK_DIR/input.aff"
cat "$MOCK_DIR/expanded"
""")
        result = self.run_generate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.mock_dir / "input.dic").read_bytes(), dic)
        self.assertEqual((self.mock_dir / "input.aff").read_bytes(), aff)
        self.assertEqual(
            (self.work_dir / CANDIDATE).read_text(encoding="utf-8"),
            "kotów > kot\nżółwie > żółw\n",
        )
        self.assertIn("sjp-hunspell-pl-20300102.zip", result.stdout)
        self.assertIn(hashlib.sha256((self.mock_dir / "sjp.zip").read_bytes()).hexdigest(), result.stdout)

    def test_invalid_set_keeps_existing_candidate(self) -> None:
        (self.work_dir / CANDIDATE).write_text(OLD_CANDIDATE)
        for aff in ("SET UTF-16\n", "", "SET ISO8859-2\nSET UTF-8\n"):
            with self.subTest(aff=aff):
                self.write_dictionary({"pl_PL.dic": "1\nkot/B\n", "pl_PL.aff": aff})
                result = self.run_generate()
                self.assert_failed_keeping_old_candidate(result)
                self.assertIn("SET", result.stderr)

    def test_missing_hunspell_link_keeps_existing_candidate(self) -> None:
        (self.work_dir / CANDIDATE).write_text(OLD_CANDIDATE)
        (self.mock_dir / "index.html").write_text('<a href="other.zip">other</a>')
        result = self.run_generate()
        self.assert_failed_keeping_old_candidate(result)
        self.assertIn("Hunspell", result.stderr)

    def test_curl_gets_fail_flag_and_time_limits(self) -> None:
        result = self.run_generate()
        self.assertEqual(result.returncode, 0, result.stderr)
        args = (self.mock_dir / "curl.args").read_text().splitlines()
        self.assertEqual(args.count("-fsSL"), 2)
        for flag, limit in (("--connect-timeout", "15"), ("--max-time", "300")):
            self.assertEqual([args[i + 1] for i, arg in enumerate(args) if arg == flag], [limit, limit])

    def test_replaces_existing_candidate_atomically(self) -> None:
        candidate = self.work_dir / CANDIDATE
        candidate.write_text(OLD_CANDIDATE)
        old_inode = candidate.stat().st_ino
        result = self.run_generate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(candidate.read_text(encoding="utf-8"), EXPECTED)
        self.assertNotEqual(candidate.stat().st_ino, old_inode)
        self.assertEqual(stat.S_IMODE(candidate.stat().st_mode), 0o644)
        self.assertEqual(os.listdir(self.work_dir), [CANDIDATE])

    def test_failed_replace_removes_temporary_file(self) -> None:
        (self.work_dir / CANDIDATE).mkdir()
        result = self.run_generate()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        # Only a rename reports two paths, so the run did reach os.replace.
        self.assertRegex(result.stderr, r"IsADirectoryError: .*\.tmp' -> 'pl_wordforms\.txt'")
        self.assertEqual(os.listdir(self.work_dir), [CANDIDATE])

    def test_keeps_foreign_temporary_files(self) -> None:
        self.write_mock("python3", MOCK_PYTHON)
        result = self.run_generate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.work_dir / CANDIDATE).read_text(encoding="utf-8"), EXPECTED)
        foreign = sorted(self.work_dir.glob("pl_wordforms.txt.*.tmp"))
        self.assertEqual(len(foreign), 2, os.listdir(self.work_dir))
        self.assertEqual([path.read_text() for path in foreign], ["cudzy\n"] * 2)
        self.assertEqual(len(os.listdir(self.work_dir)), 3)

    def test_unmunch_failure_keeps_existing_candidate(self) -> None:
        (self.work_dir / CANDIDATE).write_text(OLD_CANDIDATE)
        self.assert_failed_keeping_old_candidate(self.run_generate(MOCK_UNMUNCH_EXIT="1"))

    def test_curl_failure_keeps_existing_candidate(self) -> None:
        (self.work_dir / CANDIDATE).write_text(OLD_CANDIDATE)
        self.assert_failed_keeping_old_candidate(self.run_generate(MOCK_CURL_EXIT="22"))

    def test_archive_without_dictionary_files_fails(self) -> None:
        self.write_dictionary({"README.txt": "brak słownika\n"})
        result = self.run_generate()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(".dic or .aff not found", result.stdout)
        self.assertFalse((self.work_dir / CANDIDATE).exists())


if __name__ == "__main__":
    unittest.main()
