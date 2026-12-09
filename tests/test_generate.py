"""Tests for generate.sh with curl and unmunch replaced by local mocks."""

from __future__ import annotations

import os
import stat
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

GENERATE = Path(__file__).resolve().parent.parent / "generate.sh"
CANDIDATE = "pl_wordforms.txt"
OLD_CANDIDATE = "stary > kandydat\n"
EXPECTED = "domkiem > dom\ndomy > dom\nkotem > kot\nkoty > kot\n"

MOCK_CURL = """#!/bin/sh
printf '%s\\n' "$@" > "$MOCK_DIR/curl.args"
[ "${MOCK_CURL_EXIT:-0}" -eq 0 ] || exit "$MOCK_CURL_EXIT"
while [ "$#" -gt 1 ]; do
    if [ "$1" = -o ]; then cp "$MOCK_DIR/sjp.zip" "$2"; fi
    shift
done
"""
MOCK_UNMUNCH = """#!/bin/sh
printf '%s\\n' dom domy domek domkiem kot koty kotem xyz
exit "${MOCK_UNMUNCH_EXIT:-0}"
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
        for name, script in (("curl", MOCK_CURL), ("unmunch", MOCK_UNMUNCH)):
            mock = self.mock_dir / name
            mock.write_text(script)
            mock.chmod(0o755)
        self.write_dictionary({"pl_PL.dic": "3\ndom/A\nkot/B\ndomek\n", "pl_PL.aff": ""})

    def write_dictionary(self, members: dict[str, str]) -> None:
        with zipfile.ZipFile(self.mock_dir / "sjp.zip", "w") as zipped:
            for name, content in members.items():
                zipped.writestr(name, content)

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

    def test_download_fails_on_http_errors_and_stalls(self) -> None:
        self.run_generate()
        args = (self.mock_dir / "curl.args").read_text().splitlines()
        self.assertIn("-fsSL", args)
        self.assertIn("--connect-timeout", args)
        self.assertIn("--max-time", args)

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
        self.assertEqual(os.listdir(self.work_dir), [CANDIDATE])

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
