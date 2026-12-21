# QF-Bench

## Overview

The adapter packages 25 quantitative finance coding tasks. Each task includes its own build context, reference solution and verifier. Seven tasks award partial credit. The other 18, including the three pilot tasks, use binary scores.

| Source | Tasks |
|---|---:|
| [Selected QF-Bench tasks (PR #239)](https://github.com/QF-Bench/QuantitativeFinance-Bench/tree/18c315b4979a0001a99b97716c765d7bcd5d528e/tasks) | 14 |
| [Supplemental QF-Bench tasks (PR #240)](https://github.com/QF-Bench/QuantitativeFinance-Bench/tree/b19e856d71d6992a2da5a466b3458c364ed4b71b/tasks) | 11 |

## What is QF-Bench?

[QuantitativeFinance-Bench](https://github.com/QF-Bench/QuantitativeFinance-Bench/blob/18c315b4979a0001a99b97716c765d7bcd5d528e/README.md) tests whether coding agents can use financial data to produce reproducible analyses. Tasks include option pricing, strategy backtesting and factor modeling.

## Adapter Features

The [generator](src/qf_bench/adapter.py) reads two pinned Git revisions, packages the shared sandbox in each task and adds Harbor registry metadata. The default split contains all 25 tasks. `--split parity` selects the three tasks used in the December 5 pilot. Both splits use Harbor's built-in agents.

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

After generating the tasks, run the reference solutions from the adapters repository root.

```bash
harbor run -c src/qf-bench/run_qf-bench.yaml
```

The [post-review checks](evidence/oracle-review.json) passed **25/25** reference solutions in Harbor 0.23.0 with Docker, zero errors and zero retries. On the three pilot tasks plus `systematic-trend-cta` and `clustering-pairs-trading`, both the original pytest modules and the revised verifiers accepted the reference submission and rejected an empty submission. These local checks used preinstalled dependencies and no model calls. The model results below cover only the earlier three-task pilot.

The [submitted oracle run](evidence/oracle.json) passed **25/25** tasks with no errors or retries under Harbor 0.23.0 and Docker. The [screenshot](evidence/oracle.png) and results describe the submitted version, before the review fixes.

[Registry publication](https://github.com/harbor-framework/harbor-datasets/pull/347) is pending. After publication, verify the registered dataset with

```bash
harbor run -d qf-bench/qf-bench -a oracle
```

## Usage: Create Task Directories

```bash
cd src/qf-bench
uv run --locked qf-bench --output-dir ../../datasets/qf-bench
uv run --locked qf-bench --split parity --output-dir ../../datasets/qf-bench-parity
```

Use separate output directories. `--overwrite` replaces only the requested tasks and leaves other task directories intact.

## Comparison with Original Benchmark (Parity)

| Pilot task | Coverage |
|---|---|
| `american-option-fd-new` | American option pricing |
| `bollinger-backtest-aapl` | Trading strategy backtesting |
| `fama-french-factor-model-new` | Equity factor modeling |

| Agent | Model | Metric | Runs per side | Dataset size | Original (mean ± SEM) | Harbor (mean ± SEM) |
|---|---|---|---|---|---|---|
| Qwen Code 0.10.1 | Claude Haiku 4.5 (`claude-haiku-4-5`) | Mean binary verifier reward (0–1) | 3 | 3 of 25 (12%) | 0.444444 ± 0.111111 | 0.333333 ± 0.000000 |

We selected one pricing, one backtesting and one factor-modeling task from the 14 tasks in PR #239. Each round scored Haiku once per task on each side, for 18 scored trials. The table reports sample SEM across the three round means.

| Task set | Round 1 | Round 2 | Round 3 | Trials passed |
|---|---:|---:|---:|---:|
| Original (QF-Bench PR #239) | 2/3 | 1/3 | 1/3 | 4/9 |
| Harbor adapter | 1/3 | 1/3 | 1/3 | 3/9 |

The round-score ranges overlap at 1/3. The **MSE between the three paired round means** is 1/27 (0.037037). Across the nine paired task rewards, only the American option in round 1 differed, giving a task-level MSE of 1/9 (0.111111). Equal binary rewards can hide different failed checks. For example, all six Bollinger trials failed the ledger test, with different discrepancies across trials.

[Recorded results](parity_experiment.json) · [Adapter PR #81](https://github.com/harbor-index/adapters/pull/81) · [Dataset PR #347](https://github.com/harbor-framework/harbor-datasets/pull/347) · [Evidence PR #346](https://huggingface.co/datasets/harborframework/parity-experiments/discussions/346) · [Verified evidence files](https://huggingface.co/datasets/jojocat001/qf-bench-parity-experiments/tree/c820555e33db4fcd08c3796716ebe13cd8f99a37/adapters/qf-bench)

To reproduce the historical setup, use the [submitted adapter checkout](https://github.com/PQCat/adapters/tree/bb4923b5742ee9c430246fb593957b1d93e827c1/src/qf-bench) at `bb4923b5742ee9c430246fb593957b1d93e827c1`. It contains the same generator as the [pilot revision](https://github.com/PQCat/adapters/tree/d2da68d47b72e15765abe9037caaa85b28caa6cb/src/qf-bench) plus the Compose file used below. Generate the parity split in that checkout as shown above. In Bash, from its `src/qf-bench` directory, set `QF_SOURCE` to the absolute path of a clean QF-Bench checkout at `18c315b4979a0001a99b97716c765d7bcd5d528e`. Supply the PP API key through the environment. These commands incur inference charges.

```bash
(
  set -eu
  : "${QF_SOURCE:?Set QF_SOURCE to the pinned QF-Bench checkout}"
  : "${OPENAI_API_KEY:?Set OPENAI_API_KEY to your PP API key}"
  export OPENAI_API_KEY
  export OPENAI_BASE_URL=https://app.ppapi.ai/v1
  QF_PARITY=../../datasets/qf-bench-parity
  selectors=()
  for task in american-option-fd-new bollinger-backtest-aapl fama-french-factor-model-new; do
    for dataset in "$QF_SOURCE/tasks" "$QF_PARITY"; do
      test -f "$dataset/$task/task.toml" || { echo "Missing task $dataset/$task" >&2; exit 1; }
    done
    selectors+=(-i "$task")
  done
  docker build -t qf-parity-preflight/sandbox:18c315b -t finance-bench-sandbox:latest \
    -f "$QF_SOURCE/docker/sandbox.Dockerfile" "$QF_SOURCE"

  runner=(uvx --from 'harbor==0.23.0' harbor run)
  settings=(-a qwen-coder --ak version=0.10.1 --ak "base_url=$OPENAI_BASE_URL"
    -m claude-haiku-4-5 -k 1 -n 2 --force-build --extra-docker-compose "$PWD/evidence/parity-base.yaml"
    --ve UV_HTTP_TIMEOUT=120)
  for round in 1 2 3; do
    "${runner[@]}" "${settings[@]}" "${selectors[@]}" --job-name "round-$round-original" -p "$QF_SOURCE/tasks"
    "${runner[@]}" "${settings[@]}" "${selectors[@]}" --job-name "round-$round-adapted" -p "$QF_PARITY"
  done
)
```

## Notes & Caveats

**Baseline and coverage.** Both source revisions are snapshots from open, unmerged QF-Bench PRs [#239](https://github.com/QF-Bench/QuantitativeFinance-Bench/pull/239) and [#240](https://github.com/QF-Bench/QuantitativeFinance-Bench/pull/240) as of December 20, 2026. The pilot compares the original tasks at the pinned PR #239 revision with their Harbor packaging. It does not measure agreement with upstream `main`, later revisions, the 11 supplemental tasks or post-review verifier changes. Fama–French passed every attempt on both sides and Bollinger passed none.

Both sides used the same PP API model alias. The gateway did not identify a dated model snapshot. Two American-option trials reached the 40-minute limit and earned a scored zero after verification. Two attempts interrupted by the provider were repeated, one on each side. The contributor paid $47.54 for the pilot.

**Packaging and verification.** Both revisions use the same shared sandbox recipe. The original pilot used unmodified instructions and test suites for all three tasks. The revised generator removes source markers from prompts, Dockerfiles, metadata and scripts. It updates the clustering plot helper’s integrity check to match the cleaned file. The Hull–White example uses `/output` as the fallback for `OUTPUT_DIR`, matching the task text, reference solution and verifier. Task requirements, financial inputs and solution logic are unchanged. It [checks seven replay inputs across five tasks](src/qf_bench/replay_inputs.py) against SHA-256 digests from the pinned source files so changes to the agent's working files cannot redefine the expected results.

Thirteen tasks use pytest with pinned direct dependencies in an isolated environment installed during the image build. The other 12 run Python checks directly. In particular, the supplemental [verifier patches](src/qf_bench/verifier-patches) let `systematic-trend-cta` replay the strategy and `clustering-pairs-trading` compute reference data once, check six tables and the report, and render eight charts in a temporary directory. A verifier startup failure leaves the task unscored. An invalid submission earns the score defined by its verifier.

The [pinned evidence mirror](https://huggingface.co/datasets/jojocat001/qf-bench-parity-experiments/tree/c820555e33db4fcd08c3796716ebe13cd8f99a37/adapters/qf-bench) contains the pilot and oracle records. The shared Hugging Face repository reached its file limit, so the evidence PR links to this revision. The [source license](https://github.com/QF-Bench/QuantitativeFinance-Bench/blob/18c315b4979a0001a99b97716c765d7bcd5d528e/LICENSE) is CC BY-NC 4.0.

## Installation / Prerequisites

Git, Python 3.12+ on Linux or macOS, uv, Docker, and Harbor. The revised tasks install grading dependencies at image build time. The historical pilot uses the original verifiers, which fetch dependencies at grading time.

## Troubleshooting

- If Git cannot fetch a pinned revision, pass `--repo-path /path/to/local/repo` with the required Git objects. The generator reads committed files and ignores working-tree edits.
- If a build fails, inspect the generated `environment/Dockerfile` and its bundled requirements alongside the [upstream sandbox recipe](https://github.com/QF-Bench/QuantitativeFinance-Bench/blob/18c315b4979a0001a99b97716c765d7bcd5d528e/docker/sandbox.Dockerfile).
- If the parity command reports a missing task, regenerate the split into a fresh directory and check both task paths before starting any trials.

## Citation

```bibtex
@misc{quantitativefinancebench2026,
    title        = {{QuantitativeFinance-Bench}: Benchmarking {AI} Agents on Real-World Quantitative Finance Tasks},
    howpublished = {Accepted poster at the Agenthon workshop at {NeurIPS} 2026},
    year         = {2026},
    url          = {https://www.agenthon.net/#posters},
}
```

## Authors & Contributions

[QF-Bench contributors](https://github.com/QF-Bench/QuantitativeFinance-Bench/graphs/contributors) · [Adapter contributor](https://github.com/PQCat)
