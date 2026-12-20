"""Render the selected verifier entry point without changing its scoring rules."""

from pathlib import Path

# The barrier task has its own upstream pins. In the other uvx scripts the
# numerical dependencies used to be resolved afresh during every evaluation.
_STANDARD = "numpy==2.4.6 pandas==3.0.3 scipy==1.17.1 pillow==12.3.0"
_BARRIER = "numpy==2.2.3 pandas==2.2.3 scipy==1.15.2"


def verifier_layer(task_id: str) -> str:
    packages = _BARRIER if task_id == "barrier-garch-var" else _STANDARD
    return (
        "\n\n# Isolate the verifier from the solution's runtime dependencies.\n"
        "RUN python3 -m venv /opt/qf-verifier && /opt/qf-verifier/bin/python -m pip install "
        "--no-cache-dir pytest==8.4.1 pytest-json-ctrf==0.3.5 " + packages
    )


def pytest_command(python: str = "/opt/qf-verifier/bin/python", flags: str = "") -> str:
    # Exit 1 also covers bootstrap errors. Reserve status 10 specifically for
    # a pytest session that completed and reported one or more failing tests.
    return (
        f"{python} -I -B -c 'import pytest, sys; "
        "result = pytest.main(sys.argv[1:]); "
        "sys.exit(10 if result == pytest.ExitCode.TESTS_FAILED else result)' "
        f"-p no:cacheprovider --ctrf /logs/verifier/ctrf.json {flags}/tests/test_outputs.py -rA"
    )


def verifier_fields(task: Path, uses_pytest: bool) -> dict[str, str]:
    script = (task / "tests/test.sh").read_text(encoding="utf-8")
    passed, failed = 'echo 1 > "$reward"', 'echo 0 > "$reward"'
    if uses_pytest:
        if "uvx" not in script or "pytest==8.4.1" not in script:
            raise ValueError(f"Unexpected pytest runner in {task.name}")
        if "partial credit" in script:
            # The original verifier writes a fractional score even when the
            # assertion for a PERFECT answer fails. Never replace that score.
            passed = failed = 'test -s "$reward"'
        command = 'CHART_PYTHON="$(command -v python3)" ' + pytest_command()
    else:
        # The direct runner reserves 10 for a completed negative assessment.
        # A missing interpreter (127) or unexpected Python exception (1) is unscored.
        runner = Path(__file__).parent / "direct_runner.py"
        (task / "tests/run_checks.py").write_bytes(runner.read_bytes())
        command = "python3 -I -B run_checks.py"
    return dict(run_checks=command, invalid_status="10", passed=passed, failed=failed)
