"""Exercise all seven generated reader expressions without a model or Docker."""

import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from qf_bench.replay_inputs import guard_replay_inputs

# Small, independent reproductions of the original verifier call sites.
_READERS = {
    "bollinger-backtest-aapl": {"aapl_prices.csv": "pd.read_csv(INPUT_FILE)"},
    "momentum-backtest": {"spy_prices.csv": "pd.read_csv(INPUT_FILE)"},
    "fama-french-factor-model-new": {
        "stock_prices.csv": 'pd.read_csv(input_dir / "stock_prices.csv", index_col=0)',
        "ff3_factors_daily.csv": 'pd.read_csv(input_dir / "ff3_factors_daily.csv", index_col=0)',
    },
    "hull-white-swaption": {
        "market_data.json": 'json.load(open(os.environ.get("MARKET_DATA", "/app/market_data.json")))',
    },
    "systematic-trend-cta": {
        "prices.csv": 'pd.read_csv("/app/prices.csv")',
        "params.json": 'json.loads(Path("/app/params.json").read_text())',
    },
}


class ReplayInputTests(unittest.TestCase):
    def test_verifiers_consume_only_authenticated_bytes(self):
        for task_id, readers in _READERS.items():
            with self.subTest(task=task_id), tempfile.TemporaryDirectory() as tmp:
                task = Path(tmp) / task_id
                data = task / "environment/data"
                data.mkdir(parents=True)
                verifier = task / "tests/test_outputs.py"
                verifier.parent.mkdir()
                output = "OUT" if task_id == "systematic-trend-cta" else "OUTPUT_DIR"
                verifier.write_text(
                    f"import os, json\nfrom pathlib import Path\n{output} = None\n"
                    + "\n".join(f"def read_{i}(): return {r}" for i, r in enumerate(readers.values()))
                )
                for name in readers:
                    (data / name).write_bytes(b'{"fixture": 1}' if name.endswith(".json") else b"a\n7\n")
                guard_replay_inputs(task)
                namespace = {
                    "pd": SimpleNamespace(read_csv=lambda stream, **kwargs: stream),
                    "input_dir": data,
                    "INPUT_FILE": data / next(iter(readers)),
                }
                exec(verifier.read_text().replace("/app/", f"{data}/"), namespace)
                with patch.dict(os.environ, {"MARKET_DATA": str(data / "market_data.json")}):
                    for i, name in enumerate(readers):
                        path = data / name
                        read = namespace[f"read_{i}"]
                        original = path.read_bytes()
                        result = read()
                        path.write_bytes(original + b" ")
                        if name.endswith(".json"):
                            self.assertEqual(result, {"fixture": 1})
                        else:
                            self.assertEqual(result.read(), original)
                        with self.assertRaisesRegex(AssertionError, "Changed replay input"):
                            read()
                        path.unlink()
                        with self.assertRaisesRegex(AssertionError, "Missing replay input"):
                            read()

    def test_unrecognized_source_is_left_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            task = Path(tmp) / "momentum-backtest"
            (task / "environment/data").mkdir(parents=True)
            (task / "environment/data/spy_prices.csv").write_text("sample")
            verifier = task / "tests/test_outputs.py"
            verifier.parent.mkdir()
            verifier.write_text("prices = pd.read_csv(other_source)\n")
            with self.assertRaisesRegex(ValueError, "Unexpected replay input reader"):
                guard_replay_inputs(task)
            self.assertEqual(verifier.read_text(), "prices = pd.read_csv(other_source)\n")
