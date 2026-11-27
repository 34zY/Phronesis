# Benchmark

## What was compared

Five comparison rows, on the same 171 contexts. The first two don't use the model; the next two use the same prompt and the same parameters:

- **Always STOP**: never runs a script.
- **Simple rule**: fixed priority among the candidates, `STOP` if none matches.
- **Phronesis Safetensors**: the model used by `nmap_select.py`.
- **Phronesis GGUF Q8_0**: the portable format for llama.cpp.
- **Oracle**: the best action observed for each context. It is a theoretical ceiling, not an executable method.

The set contains 171 lab contexts, split into 57 families with 3 states per family. For 114 contexts, the best decision is `STOP`. For 57, an action brings a gain. Decoding is greedy, with 32 tokens and a fixed seed.

**Regret** is the difference between the reward of the best action and that of the chosen action. Lower is better. The **Agreement excluding STOP** column only counts the 57 contexts where an action is useful. An **invalid output** is an answer that is neither a supplied id nor `STOP`.

## Results

| Method | Agreement with optimal action | Agreement excluding STOP | Mean regret | STOP | Invalid outputs |
|---|---:|---:|---:|---:|---:|
| Always STOP | 66.7 % | 0.0 % | 0.1141 | 100 % | 0 % |
| Simple rule | 0.6 % | 1.8 % | 0.0458 | 0 % | 0 % |
| **Phronesis Safetensors** | **87.1 %** | **61.4 %** | **0.000056** | **66.7 %** | **0 %** |
| Phronesis GGUF Q8_0 | 25.7 % | 59.6 % | 0.0325 | 10.5 % | 1.2 % |
| Phronesis GGUF Q8_0, JSON schema | 24.6 % | 59.6 % | 0.0209 | 9.4 % | 0 % |
| Oracle (ceiling, not executable) | 100 % | 100 % | 0 | 66.7 % | 0 % |

Latency is measured per decision, without warm-up, on a 16-thread CPU with 64 GB of RAM. Safetensors takes a median of 7.4 s with a p95 of 8.5 s. GGUF takes a median of 1.8 s with a p95 of 2.3 s.

## Reading the results

The Safetensors model stops on all 114 contexts where `STOP` is optimal and never stops on the 57 actionable contexts. On those 57, it picks the exactly optimal action 35 times. Its other choices stay close to the optimum, hence a mean regret of 0.000056.

Always STOP reaches 66.7 % agreement only because 114 of the 171 contexts have `STOP` as the right answer. It finds none of the 57 useful actions. The simple rule never stops and rarely finds the right action, but its regret is still better than always STOP.

The GGUF Q8_0 is not a decision-level equivalent of the Safetensors model. Its row in the table uses a lenient parser that strips Markdown fences. Under strict JSON, 54.4 % of its outputs can't be parsed. Even with the lenient parser, it rarely stops and its regret stays at 0.0325.

The 66.7 % `STOP` rate reflects how the set is composed. It does not mean that a third of scans can be avoided in practice.

## Limits

- **This is not a generalization test.** The 171 contexts were used to train the model. The benchmark measures situations it has already seen.
- The lab is controlled: known services and versions, no client engagements.
- Single run, with one seed and greedy decoding.
- Latencies depend on the machine and its load.
- Both formats share the same weights, but Q8_0 quantization changes the decisions.
- The benchmark measures the model on fixed candidate sets. In real use, the bundled library may offer other candidates.

## Quick check

```powershell
python nmap_select.py --xml examples/quickstart-scan.xml --top 8
```

This command checks that the model loads and picks a script on the demo XML, with no network traffic. It does not reproduce the table.

!!! note "Reproduction data"
    The training and evaluation contexts are not published in the repository. The measurement commands on this page document the protocol. Raw results are in `reports/`.

## Ranked suggestions

The `phronesis suggest` path scores every candidate in the list with the same model, then normalizes the scores. The commands that measure it offline, with no network traffic, are grouped further down, in the "Outside the training data" section.

Measured at temperature 1.0 (the shipped value). Both splits come from the distillation corpus: these numbers are **in-sample**.

| Split | Contexts | Top-1 | MRR | NDCG@5 | NLL | Brier | ECE | STOP | Regret | Median |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| test | 171 | 87.13 % (82.5 to 91.2) | 0.936 | 0.9999 | 0.587 | 0.233 | 0.120 | 66.7 % | 0.000056 | 12.7 s |
| validation | 147 | 86.39 % (81.6 to 91.2) | 0.932 | 0.9999 | 0.565 | 0.237 | 0.123 | 66.7 % | 0.000039 | 16.1 s |

These medians date from the bfloat16 computation. On CPU, the model now runs in float32. On the 171 test contexts, top-1, MRR, STOP and regret don't change, NLL goes from 0.587 to 0.589, and the median drops to 0.37 s per context (`reports/suggestions-test-fp32-test.json`).

On the test split, top-1 agreement between sequence ranking and generation is 100 % over 171 contexts, with no invalid output: ranking reproduces the single-action mode's decision exactly. NDCG stays close to 1 because candidate rewards are very tightly packed; the meaningful gap shows in top-1, MRR and regret. The best NLL is reached at a temperature of 3.0, while the shipped value is 1.0: calibration has to settle that, not this table.

## Outside the training data

The 171 benchmark contexts are in the distillation corpus. To measure something else, 124 contexts were taken from `rlvr-53`, `rlvr-real` and `rlvr-synth`, which are absent from `data/distill.jsonl`. The non-overlap proof is exact: zero identities shared with the distilled rows. Nineteen contexts remain close after masking host, port and service.

| Set | Contexts | Top-1 | MRR | NDCG@5 | NLL | ECE | STOP | Regret |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| test, in-sample | 171 | 87.13 % | 0.936 | 0.9999 | 0.587 | 0.120 | 66.7 % | 0.000056 |
| fresh, outside training | 124 | **0.81 %** | 0.135 | 0.153 | 6.522 | 0.657 | 0 % | 0.227 |

The model does not generalize to these contexts. It never answers `STOP`, even though 44 of the 124 contexts have `STOP` as the optimal action. The fresh states are also larger: 14 candidates and about 1,220 prompt tokens, versus 3 to 5 candidates and 340 to 590 tokens in the training corpus.

Two checks rule out a measurement error. Ranking doesn't depend on the number of candidates: limiting each row to 3 candidates, fresh top-1 stays at 6.0 %. And a temperature fit on this fresh set, with 86 fitting contexts and 38 validation contexts, gives a temperature of 10.0, the upper bound of the grid, with a top-1 of 2.6 % on validation. So on these states the model is both wrong and overconfident.

The shipped file `nseft/calibration.json` is deliberately left unchanged: `calibration_scope: none`, temperature 1.0, `calibrated: false`. The full report is in `reports/calibration-fresh.json`.

In practice: the displayed probabilities only make sense on states close to the training corpus lab. On an unknown target or environment, the recommendation is not reliable.

!!! warning "Safeguard"
    `phronesis suggest` flags every port whose state falls outside the training corpus range, meaning more than 5 candidates or more than 677 prompt tokens. The JSONL output then carries `"in_training_range": false`, and a warning summarizes how many ports are affected.

```powershell
python scripts\benchmark_suggestions.py --split test --generation
python scripts\measure_agreement.py

python scripts\build_fresh_contexts.py
python scripts\benchmark_suggestions.py --contexts data\fresh-contexts.jsonl --tag fresh
python scripts\calibrate_probabilities.py --rows reports\fresh-test.rows.jsonl --fresh --allow-calibrated --output reports\calibration-fresh.json
```

!!! warning "Calibration writes `nseft/calibration.json` by default"
    `calibrate_probabilities.py` replaces the shipped file if `--output` isn't given. The shipped file states `calibration_scope: none` and a temperature of 1.0. An in-sample fit changes the displayed probabilities: keep `--output` pointing to a separate file until the fresh set is validated.

The fresh set contains 124 contexts, 118 unique entries. Nineteen are `near`: their state becomes identical to a distilled state after masking host, port and service. The `--exclude-near` option of `calibrate_probabilities.py` removes them for a stricter fit.

`benchmark_suggestions.py` writes `reports/suggestions-<split>.json`, `.md`, `.csv` and the per-context scores. `measure_agreement.py` compares the sequence top-1 with the generation top-1 on the same prompts. `calibrate_probabilities.py` fits the temperature on validation and writes `nseft/calibration.json`.

Measurements on the `data/rlvr-full/prepared` splits remain **in-sample**: `rlvr-full2`, which was used for distillation, contains these same contexts. The `rlvr-53`, `rlvr-real` and `rlvr-synth` contexts are absent from `data/distill.jsonl` and serve as the fresh set. `calibrated: true` requires a separate validation on this fresh set, not a fit on the same rows.
