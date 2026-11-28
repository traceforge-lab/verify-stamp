import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "plugins/verify-stamp/verify_stamp.py"


class VerifyStampTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.git("init", "-q")
        self.file = self.root / "source.txt"
        self.file.write_text("first", encoding="utf-8")
        self.git("add", "source.txt")
        self.plan({"unit": [sys.executable, "-c", "raise SystemExit(0)"]})

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, capture_output=True, check=True)

    def plan(self, checks):
        (self.root / ".verify-stamp.json").write_text(json.dumps({"checks": checks}), encoding="utf-8")

    def command(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.root,
                              capture_output=True, text=True)

    def assert_state(self, state, exit_code=None):
        result = self.command("status")
        self.assertEqual(result.returncode, int(state != "passed"), result.stderr)
        check = json.loads(result.stdout)["checks"]["unit"]
        self.assertEqual(check["state"], state)
        self.assertEqual(check.get("exit_code"), exit_code)

    def test_missing_passed_and_stale_after_same_length_edit(self):
        self.assert_state("missing")
        self.assertEqual(self.command("run", "unit").returncode, 0)
        self.assert_state("passed", 0)
        self.file.write_text("later", encoding="utf-8")
        self.assert_state("stale")

    def test_untracked_files_and_index_affect_freshness(self):
        self.assertEqual(self.command("run", "unit").returncode, 0)
        (self.root / "new file.txt").write_text("added", encoding="utf-8")
        self.assert_state("stale")
        self.assertEqual(self.command("run", "unit").returncode, 0)
        self.git("add", "new file.txt")
        self.assert_state("stale")

    def test_flags_edits_made_by_the_check(self):
        write_file = "from pathlib import Path; Path('source.txt').write_text('edited')"
        self.plan({"unit": [sys.executable, "-c", write_file]})
        result = self.command("run", "unit")
        self.assertEqual(result.returncode, 1)
        self.assertIn("stale (command exit 0)", result.stderr)
        self.assert_state("stale")

    def test_records_real_failure_and_plan_changes(self):
        self.plan({"unit": [sys.executable, "-c", "raise SystemExit(7)"]})
        self.assertEqual(self.command("run", "unit").returncode, 1)
        self.assert_state("failed", 7)
        self.plan({"unit": [sys.executable, "-c", "raise SystemExit(0)"]})
        self.assert_state("stale")

    def test_ignored_output_does_not_invalidate_a_pass(self):
        (self.root / ".gitignore").write_text("generated.txt\n", encoding="utf-8")
        write_file = "from pathlib import Path; Path('generated.txt').write_text('output')"
        self.plan({"unit": [sys.executable, "-c", write_file]})
        self.assertEqual(self.command("run", "unit").returncode, 0)
        self.assert_state("passed", 0)
