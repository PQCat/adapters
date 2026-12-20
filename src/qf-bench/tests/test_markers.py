"""Check staged source cleanup and digest preservation on small, synthetic tasks."""

from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from qf_bench.markers import clear_task_markers


LABEL = b" ".join((b"finance-bench-canary", b"GUID", b"11111111-2222-3333-4444-555555555555"))
COMMENT = b"# " + LABEL + b"\n"


class MarkerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.task = Path(folder.name)

    def put(self, name, content):
        path = self.task / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def test_only_standalone_markers_and_module_docstring_lines_are_removed(self):
        body = b'example = """\n' + COMMENT + LABEL + b'\n"""\n'
        py = self.put("backtest.py", b'"""Title\n' + LABEL + b'\n"""\n' + COMMENT + body)
        shell = self.put("solution/solve.sh", b"#!/bin/bash\n" + COMMENT + b"echo done\n")
        toml = self.put("task.toml", COMMENT + b"[task]\r\n")
        fixture = self.put("environment/data/example.csv", COMMENT)
        clear_task_markers(self.task)
        self.assertEqual(py.read_bytes(), b'"""Title\n"""\n' + body)
        self.assertEqual(shell.read_bytes(), b"#!/bin/bash\necho done\n")
        self.assertEqual(toml.read_bytes(), b"[task]\r\n")
        self.assertEqual(fixture.read_bytes(), COMMENT)

    def test_rebinds_existing_pin_and_is_idempotent(self):
        code = b"def draw(): pass\n"
        helper = self.put("environment/plot_clusters.py", COMMENT + code)
        pin = sha256(helper.read_bytes()).hexdigest().encode()
        verifier = self.put("tests/test_outputs.py", COMMENT + b'expected = "' + pin + b'"\n')
        clear_task_markers(self.task)
        clear_task_markers(self.task)
        self.assertEqual(helper.read_bytes(), code)
        updated = sha256(code).hexdigest().encode()
        self.assertEqual(verifier.read_bytes(), b'expected = "' + updated + b'"\n')

    def test_mismatched_upstream_pin_rejected_before_writes(self):
        helper = self.put("environment/plot_clusters.py", COMMENT + b"pass\n")
        self.put("tests/test_outputs.py", b'expected = "wrong"\n')
        with self.assertRaisesRegex(ValueError, "exactly one pin"):
            clear_task_markers(self.task)
        self.assertEqual(helper.read_bytes(), COMMENT + b"pass\n")


if __name__ == "__main__":
    unittest.main()
