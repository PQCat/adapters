"""Exercise the generated shell entry point without Docker or a model API."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from qf_bench.adapter import _render
from qf_bench.grading import verifier_fields


class GradingTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.task = Path(scratch.name)
        self.tests = self.task / "tests"
        self.tests.mkdir()
        self.logs = self.task / "logs"
        self.logs.mkdir()
        self.script = self.tests / "test.sh"
        self.reward = self.logs / "reward.txt"

    def render(self, pytest=False, partial=False):
        self.script.write_text("uvx -w pytest==8.4.1" + (" # partial credit" if partial else ""))
        _render(self.task, "tests/test.sh", **verifier_fields(self.task, pytest))
        self.script.write_text(self.script.read_text().replace("/logs/verifier", str(self.logs)))

    def grade(self, expected, **env):
        self.reward.write_text("0.5")  # a stale score must never survive a retry
        result = subprocess.run(["bash", self.script], cwd="/", env={**os.environ, **env},
                                capture_output=True, text=True)
        if expected is None:
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(self.reward.exists())
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(self.reward.read_text().strip(), expected)

    def test_startup_failure(self):
        self.render()
        shim = self.task / "python3"
        for status in (1, 127):
            shim.write_text(f"#!/bin/sh\nexit {status}\n")
            shim.chmod(0o755)
            self.grade(None, PATH=f"{self.task}:{os.environ['PATH']}")

    def test_direct_grades(self):
        self.render()
        for body, expected in [
            ("assert True", "1"), ("assert False", "0"),
            ("raise FileNotFoundError(2, 'absent', '/app/output/answer.csv')", "0"),
            ("raise FileNotFoundError(2, 'absent', '/tests/expected.csv')", None),
            ("raise RuntimeError('unexpected crash')", None),
        ]:
            with self.subTest(body=body):
                (self.tests / "test_outputs.py").write_text(f"def test_output():\n    {body}\n")
                self.grade(expected)

    def test_collection_failure(self):
        self.render()
        for script in ("import missing_grader_dependency\n", "# nothing collected\n"):
            (self.tests / "test_outputs.py").write_text(script)
            self.grade(None)

    def test_pytest_runner_failure_and_partial_credit(self):
        for partial in (False, True):
            self.render(pytest=True, partial=partial)
            shim = self.task / "python"
            self.script.write_text(self.script.read_text().replace("/opt/qf-verifier/bin/python", str(shim)))
            for status, expected in ((0, "1"), (10, "0"), (1, None), (4, None), (127, None)):
                with self.subTest(status=status, partial=partial):
                    shim.write_text(f"#!/bin/sh\necho 0.625 > '{self.reward}'\nexit {status}\n")
                    shim.chmod(0o755)
                    self.grade("0.625" if partial and expected is not None else expected)
