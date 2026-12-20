"""Authenticate the upstream fixtures that verifiers replay in a shared container."""

from hashlib import sha256
from pathlib import Path

# Each pair identifies a pinned build-context file and its expression in the verifier.
_INPUTS = {
    "bollinger-backtest-aapl": [("aapl_prices.csv", "INPUT_FILE")],
    "momentum-backtest": [("spy_prices.csv", "INPUT_FILE")],
    "fama-french-factor-model-new": [
        ("stock_prices.csv", 'input_dir / "stock_prices.csv"'),
        ("ff3_factors_daily.csv", 'input_dir / "ff3_factors_daily.csv"'),
    ],
    "hull-white-swaption": [
        ("market_data.json", 'os.environ.get("MARKET_DATA", "/app/market_data.json")'),
    ],
    "systematic-trend-cta": [
        ("prices.csv", '"/app/prices.csv"'),
        ("params.json", '"/app/params.json"'),
    ],
}

# Parse the bytes we checked, rather than reopening an agent-writable path.
_CHECK = '''

def _verified_input(path, digest):
    from hashlib import sha256
    from io import BytesIO
    from pathlib import Path

    path = Path(path)
    if not path.is_file():
        raise AssertionError(f"Missing replay input: {path.name}")
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise AssertionError(f"Changed replay input: {path.name}")
    return BytesIO(data)

'''


def guard_replay_inputs(task: Path) -> None:
    """Bind each replay to the fixture bytes from the archived Git tree."""
    if task.name not in _INPUTS:
        return
    verifier = task / "tests/test_outputs.py"
    source = verifier.read_text(encoding="utf-8")
    for name, expr in _INPUTS[task.name]:
        digest = sha256((task / "environment/data" / name).read_bytes()).hexdigest()
        checked = f'_verified_input({expr}, "{digest}")'
        if name.endswith(".csv"):
            before, after = f"pd.read_csv({expr}", f"pd.read_csv({checked}"
        elif name == "market_data.json":
            before, after = f"open({expr})", checked
        else:
            before, after = f"json.loads(Path({expr}).read_text())", f"json.load({checked})"
        if source.count(before) != 1:
            raise ValueError(f"Unexpected replay input reader: {task.name}/{name}")
        source = source.replace(before, after)

    # The five verifiers declare their output path after the imports.
    marker = "\nOUT = " if task.name == "systematic-trend-cta" else "\nOUTPUT_DIR = "
    if source.count(marker) != 1:
        raise ValueError(f"Unexpected replay verifier layout: {task.name}")
    verifier.write_text(source.replace(marker, _CHECK + marker), encoding="utf-8")
