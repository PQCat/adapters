# QF-Bench

## Overview

| Source | Tasks |
|---|---:|
| [Selected QF-Bench tasks (PR #239)](https://github.com/QF-Bench/QuantitativeFinance-Bench/tree/18c315b4979a0001a99b97716c765d7bcd5d528e/tasks) | 14 |
| [Supplemental QF-Bench tasks (PR #240)](https://github.com/QF-Bench/QuantitativeFinance-Bench/tree/b19e856d71d6992a2da5a466b3458c364ed4b71b/tasks) | 11 |

## What is QF-Bench?

> State-aware, interactive benchmark for financial/quantitative agent tasks.

[QuantitativeFinance-Bench README](https://github.com/QF-Bench/QuantitativeFinance-Bench/blob/18c315b4979a0001a99b97716c765d7bcd5d528e/README.md)

## Adapter Features

[Task selection and packaging](src/qf_bench/adapter.py)

## Generated Task Structure

```text
<task-id>/
  task.toml
  instruction.md
  environment/
  solution/
  tests/
  LICENSE
```

## Run Evaluation / Harness

From the adapters repository root, after generating the tasks, run

```bash
harbor run -c src/qf-bench/run_qf-bench.yaml
```

## Usage: Create Task Directories

```bash
cd src/qf-bench
uv run --locked qf-bench --output-dir ../../datasets/qf-bench
uv run --locked qf-bench --split parity --output-dir ../../datasets/qf-bench-parity
```

## Comparison with Original Benchmark (Parity)

| Proposed task | Coverage |
|---|---|
| `american-option-fd-new` | American option pricing |
| `bollinger-backtest-aapl` | Trading strategy backtesting |
| `fama-french-factor-model-new` | Equity factor modeling |

| Agent | Model | Metric | Runs per side | Dataset size | Original (mean ± SEM) | Harbor (mean ± SEM) |
|---|---|---|---|---|---|---|
| Qwen Code 0.10.1 (proposed) | DeepSeek V4.1 Flash (`deepseek-flash`) | Mean verifier reward | 3 proposed | 3 of 25 | Pending | Pending |

After the plan and endpoint are confirmed, use one matched attempt on each side per round. Repeat for three rounds. Set `QF_SOURCE` to a checkout of the PR #239 revision and `QF_PARITY` to the generated parity directory.

```bash
# Upstream tasks depend on this local base-image tag.
docker build -t finance-bench-sandbox:latest -f "$QF_SOURCE/docker/sandbox.Dockerfile" "$QF_SOURCE"

# Use the same gateway model ID and agent settings on both sides.
QF_MODEL_ID=deepseek-flash
harbor run -p "$QF_SOURCE/tasks" -i american-option-fd-new -i bollinger-backtest-aapl \
  -i fama-french-factor-model-new -a qwen-coder --ak version=0.10.1 -m "$QF_MODEL_ID" --ve UV_HTTP_TIMEOUT=120
harbor run -p "$QF_PARITY" -a qwen-coder --ak version=0.10.1 -m "$QF_MODEL_ID" --ve UV_HTTP_TIMEOUT=120
```

## Notes & Caveats

The adapter packages the shared sandbox recipe and its requirements inside each build context. Both source revisions use the same shared sandbox recipe. All tasks keep their original prompts, inputs and reference solutions. Two supplemental tasks use a direct Python entry point for grading. `systematic-trend-cta` runs the upstream strategy check. `clustering-pairs-trading` computes the reference data once, checks all six tables and the report, and renders the eight charts in a temporary directory. Both verifiers run without pytest. [Verifier patches](src/qf_bench/verifier-patches)

[Selected tasks](https://github.com/QF-Bench/QuantitativeFinance-Bench/pull/239) · [Supplemental tasks](https://github.com/QF-Bench/QuantitativeFinance-Bench/pull/240) · [Source license (CC BY-NC 4.0)](https://github.com/QF-Bench/QuantitativeFinance-Bench/blob/18c315b4979a0001a99b97716c765d7bcd5d528e/LICENSE)

## Installation / Prerequisites

Git, Python 3.12+ on Linux or macOS, uv, Docker, and Harbor. Some upstream verifier scripts download test dependencies at runtime.

## Troubleshooting

[Upstream shared sandbox recipe](https://github.com/QF-Bench/QuantitativeFinance-Bench/blob/18c315b4979a0001a99b97716c765d7bcd5d528e/docker/sandbox.Dockerfile)

## Citation

```bibtex
@software{quantitativefinancebench2026,
    title   = {QuantitativeFinance-Bench: A State-Aware Interactive Benchmark for Financial Agent Tasks},
    year    = {2026},
    url     = {https://github.com/QF-Bench/QuantitativeFinance-Bench},
}
```

## Authors & Contributions

[QF-Bench contributors](https://github.com/QF-Bench/QuantitativeFinance-Bench/graphs/contributors) · [Adapter contributor](https://github.com/PQCat)
