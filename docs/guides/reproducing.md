# Reproducing and extending Regression Lens

This guide takes you from a fresh clone to each of our results. Pick the level
you need; each one builds on the one before.

| Level | What you get | What you need | Time | API cost |
|---|---|---|---|---|
| [1. Set up](#1-set-up) | Working environment, passing tests | Python 3.10+ | ~2 min | $0 |
| [2. Check our results](#2-check-the-committed-results) | Rebuilds the result tables from committed reports and confirms they match | Level 1 | ~1 min | $0 |
| [3. Get the data](#3-get-the-data) | Design2Code-derived pairs and the pinned DiffSpot release | Disk space; Playwright to regenerate Design2Code pairs | 10 min – hours | $0 |
| [4. Train on Design2Code](#4-train-and-validate-on-design2code) | One detector per track, scored on the fixed validation split | Level 3, CUDA GPU (we used a 16 GB RTX 4080) | hours per track | $0 |
| [5. Run the DiffSpot benchmark](#5-run-the-diffspot-benchmark) | Test 1 (detector) and Test 2 (detector + Kimi + official judge) | Level 3, a trained checkpoint, an OpenRouter key | 3–8 h per track | ~$8 per track |
| [6. Extend](#6-extend-the-work) | Your own detector, prompt or dataset, scored the same way | Any of the above | — | — |

Commands below run from the repository root. On Windows, replace
`.venv/bin/python3` with `.venv\Scripts\python.exe`.

**Check before each level, and whenever something breaks:**

```bash
python3 scripts/sanity_check.py                                   # setup + committed results
python3 scripts/sanity_check.py --only data --d2c /path/to/d2c_v3 # before training
python3 scripts/sanity_check.py --only gpu                        # before training on a new machine
python3 scripts/sanity_check.py --only api --online               # before a paid Test 2 run
```

Each check runs on its own and prints PASS, FAIL, WARN or SKIP, and every FAIL
comes with the command that fixes it. Sections follow the levels below: `setup`
(1), `results` (2), `data` (3), `gpu` (4), `api` (5). It changes nothing,
downloads nothing and never prints the API key; `--online` makes one free,
read-only request that confirms the key and shows the credit left.

## 1. Set up

```bash
git clone https://github.com/realdevvora/csc490-project.git
cd csc490-project
bash scripts/setup.sh                 # Windows: powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

The script creates `.venv/`, installs the package with the tools for scoring,
tests and figures, creates `.env` from `.env.example`, and runs the tests. Expect
`107 passed, 7 skipped` without a model framework: the skipped tests need
PyTorch or the local Design2Code dataset. With a model profile installed, more
tests run (for example `134 passed, 4 skipped` with `fc-siam`).

Add the extras a later step needs, in the same command or later. Rerunning is safe.

| Profile | Adds | Needed for |
|---|---|---|
| `diffspot` | Hugging Face datasets, image tools | Preparing DiffSpot, Kimi and judge runs |
| `fc-siam` | PyTorch, Jupyter | FC-Siam-diff training and DiffSpot prediction |
| `dino` | PyTorch 2.8, torchvision, transformers | DINOv2/v3 experiments |
| `uiclip` | PyTorch, transformers | UIClip / CLIP / SigLIP experiments |

```bash
bash scripts/setup.sh diffspot fc-siam
```

For a GPU, install the matching CUDA build of PyTorch into `.venv` **before**
the model profile, for example:

```bash
.venv/bin/python3 -m pip install torch==2.8.0 torchvision==0.23.0 --index-url https://download.pytorch.org/whl/cu128
```

ConvNeXt/SAM2 runs in Google Colab; its requirements are in
[its notebook guide](../../notebooks/convnext_sam2/README.md). On the shared lab
machine, follow [lab setup](lab-setup.md) to keep environments and data off the
home-directory quota, and always call `python3`.

## 2. Check the committed results

```bash
bash scripts/verify_results.sh
```

This runs the tests, then rebuilds the four-track DiffSpot comparison
(`docs/results/diffspot/comparison.{md,csv,json}`) from each track's committed
report and confirms the rebuilt files are identical to the committed ones. It
needs no data, GPU or API key.

With the prepared DiffSpot release from step 3, it also re-scores FC-Siam-diff's
committed Test 1 predictions and re-derives the dataset fingerprint:

```bash
bash scripts/verify_results.sh --diffspot data/external/diffspot-full
```

Which results have been reproduced independently, and which are as reported by
their owner, is listed in the [DiffSpot report](../results/diffspot/README.md#dataset-fingerprints-and-verification-levels).

## 3. Get the data

Datasets are never committed. They live in ignored folders under `data/`
(see [data policy](../../data/README.md)).

### Design2Code-derived pairs (training and validation)

We built our own training data from [Design2Code](https://huggingface.co/datasets/SALT-NLP/Design2Code)
webpages. For each page we render:

- **regressions:** a single CSS change (font size, colour, spacing, …), rendered in Chromium;
- **benign pairs:** the unchanged page in Firefox and WebKit, which differ in pixels but are not bugs;
- **no-change pairs:** the unchanged page rendered twice in Chromium.

The generated dataset is not hosted publicly. To regenerate it, run
[`data/scripts/Generate_all_data.ipynb`](../../data/scripts/Generate_all_data.ipynb)
(written for Google Colab; it installs Playwright with Chromium, Firefox and
WebKit and writes `d2c_v3.zip`). Browser versions affect pixels, so a fresh render
will not be byte-identical to ours; to compare against our numbers exactly, ask
the team for the `d2c_v3` copy.

Unzip it anywhere and point the scripts at that folder (`--data-root` or `DATA_ROOT`). It must contain:

```text
d2c_v3/
  master_dataset_with_benign.json   one record per pair: images, label, mutation, target box
  master_dataset.json               regressions and no-change pairs only
  metadata/                         per-page mutation records
  screenshots/                      the rendered PNGs
```

**Always use the committed split**, [`data/splits/splits_85_15.json`](../../data/splits/splits_85_15.json):
390 training and 69 validation pages, with 25 excluded pages whose "no-change"
renders were not identical ([ADR 0004](../adr/0004-exclude-pages-with-broken-no-change-pairs.md)).
All pairs from one page stay on the same side ([ADR 0003](../adr/0003-source-page-disjoint-splits.md)).
The validation side has 1,033 pairs: 826 regressions, 138 benign and 69 no-change.

### DiffSpot (external test set, never used for training)

```bash
.venv/bin/python3 scripts/diffspot.py prepare \
  --revision c6dd79d5e1c0cbb4e7ca234c9f53c418a75e30ce \
  --out data/external/diffspot-full
```

This downloads the pinned [DiffSpot](https://huggingface.co/datasets/tencent/DiffSpot)
release (4,400 pairs: 3,900 changed across 13 change types and 3 difficulty tiers,
plus 500 identical pairs) and splits it into `inference.jsonl` (what a model may
see) and `annotations.jsonl` (answers, for scoring only). Add `--limit-pairs 4`
for a quick trial, or `--system-trust` behind a proxy that uses the OS certificate store.
Details: [DiffSpot workflow](diffspot-benchmark.md).

## 4. Train and validate on Design2Code

Every track trains on the 390 training pages, picks its checkpoint and
threshold on the 69 validation pages, and writes predictions in the
[shared prediction format](../design/prediction-format.md). The shared scorer then
computes the same metrics for every track:

```bash
.venv/bin/python3 scripts/score_predictions.py path/to/val_predictions.jsonl \
  --split data/splits/splits_85_15.json --data-root /path/to/d2c_v3 --out outputs/comparison
```

| Track | How to train | Our results |
|---|---|---|
| DINOv2 / DINOv3 | Experiment A: `scripts/run_dino_fullpage.py`; experiments B/C: `scripts/run_dino_head_experiments.sh`. Walkthrough in the [student guide](../research/dino-experiments-explained.md) and [head runs](../results/dino/head-runs.md) | [Validation report](../results/dino/trained-validation-results.md) |
| UIClip / CLIP / SigLIP | `DATA_ROOT=/path/to/d2c_v3 bash scripts/run_all_experiments.sh` (all variants, three seeds, then scores them) | [Team-split results](../results/uiclip_team_split/README.md) |
| FC-Siam-diff | [`notebooks/fc_siam_diff/train_fc_siam_diff.ipynb`](../../notebooks/fc_siam_diff/train_fc_siam_diff.ipynb); export with `scripts/export_fc_siam_predictions.py`. See [workflow](../../notebooks/fc_siam_diff/README.md) | [Validation results](../results/fc_siam_diff/README.md) |
| ConvNeXt / SAM2 | [`CSC490_ConvNeXt_SAM2_team.ipynb`](../../notebooks/convnext_sam2/CSC490_ConvNeXt_SAM2_team.ipynb) in Colab | [DiffSpot report](../results/diffspot/sam2/README.md); Design2Code numbers are in the notebook |

Each run records its seed, checkpoint hash and threshold rule. What every run
must report is in the [experiment protocol](../design/experiment-protocol.md).

## 5. Run the DiffSpot benchmark

The benchmark is frozen ([ADR 0007](../adr/0007-frozen-full-diffspot-benchmark.md)):
the checkpoint and threshold come from Design2Code validation, and **nothing is
tuned on DiffSpot**. Every pair is run.

```text
prepared DiffSpot ─▶ detector proposes one box per pair ─▶ Test 1 score
                                     │
                                     ▼
                Kimi K2.5 accepts or rejects the box and describes the change
                                     │
                                     ▼
          DiffSpot's official judge (gpt-oss-120b) grades each description ─▶ Test 2 score
```

**Test 2 needs an OpenRouter key** in `.env` (`OPENROUTER_API_KEY=...`). Both
API runners save after every pair and continue where they stopped when rerun.
Each has a spending cap (`--max-cost`); exit code 3 means the cap or your credit
ran out. Our FC-Siam-diff run cost $6.86 for Kimi and $1.07 for the judge. The
judge is the slow step (several hours at 4 parallel calls); raise `--workers` if
your account allows it.

### Easiest: FC-Siam-diff in one command

```bash
bash scripts/fc_siam_diffspot_lab.sh pilot path/to/ckpt_best.pt --data-root /path/to/d2c_v3   # 44 pairs, ~$0.10
bash scripts/fc_siam_diffspot_lab.sh full  path/to/ckpt_best.pt --data-root /path/to/d2c_v3   # all 4,400 pairs
```

The checkpoint's `config.json` must sit next to it. The script builds its own
environment and runs every step below. `full` refuses to start until a pilot
has passed with the same checkpoint and code, and stops if any script changes
mid-run.

### Any track, step by step

| Step | Command | Output |
|---|---|---|
| Freeze the configuration | `scripts/diffspot.py freeze --dataset … --spec your-spec.json --out frozen.json` (start from [`configs/diffspot.example.json`](../../configs/diffspot.example.json)) | Frozen spec with dataset, checkpoint and threshold hashes |
| Detector predictions | DINO: `scripts/dino_diffspot.py predict`; SigLIP: `scripts/uiclip_diffspot_predict.py`; FC-Siam: `scripts/fc_siam_diffspot_predict.py`; SAM2: [Colab notebook](../../notebooks/convnext_sam2/DiffSpot_SAM2_Kimi_via_PR9.ipynb) | `base.jsonl`: one score, box and point per pair |
| Test 1 | `scripts/diffspot.py score-base` | Detection and localization metrics |
| Kimi | `scripts/diffspot_kimi.py --dataset … --predictions base.jsonl --out kimi/` | Accept/reject decisions and descriptions |
| Judge inputs | `scripts/diffspot.py judge-inputs --test 2 …` | `judge_requests.jsonl` |
| Judge | `scripts/diffspot_judge.py --requests … --out judged.jsonl` | Official verdict per pair |
| Test 2 | `scripts/diffspot.py score-vlm …` | Official scores plus our extra metrics |
| Compare tracks | `scripts/build_diffspot_comparison.py` | `docs/results/diffspot/comparison.*` |

Full arguments for each step are in the [DiffSpot workflow](diffspot-benchmark.md)
and each script's `--help`. Before a full run, the 44-pair sample from the
[smoke-test guide](diffspot-smoke.md) checks that boxes land where you expect.

## 6. Extend the work

- **Add your own detector.** Train it on the committed split, choose its
  threshold on the validation pages, and write one JSON line per pair:
  `{"sample_id": …, "score": 0.8, "op_pred": null, "box": [x, y, w, h], "point": [x, y]}`
  in original screenshot pixels ([format](../design/prediction-format.md)). Score it with
  `score_predictions.py`, then follow step 5 from "Freeze". Missing optional
  outputs (type, box) count as unavailable, not as zero.
- **Try a different Kimi prompt or VLM.** The shared prompt is
  [`configs/prompts/kimi_diffspot_verification_v1.txt`](../../configs/prompts/kimi_diffspot_verification_v1.txt).
  Develop changes on Design2Code, then freeze and run DiffSpot once as a new,
  separately named round. Our [retrospective](../research/limitations-and-retrospective.md)
  lists the changes we expect to matter most (prompt skepticism, reasoning off,
  colour changes without a box).
- **Use another dataset.** `scripts/diffspot.py prepare --source-jsonl FILE`
  imports any dataset with DiffSpot's column names and local image paths.
- **Rules that keep results comparable.** Never train or tune on DiffSpot,
  never change the committed split, and record any change to labels, splits or
  scoring in a new [ADR](../adr/README.md).

## Troubleshooting

Start with `python3 scripts/sanity_check.py` (add `--d2c`, `--diffspot` or
`--online` as needed). It narrows the problem to one stage and prints the fix.

| Problem | Fix |
|---|---|
| `Disk quota exceeded` on the lab machine | Put environments and caches under `/virtual/.cache/$USER/csc490` ([lab setup](lab-setup.md)) |
| `python` points at the wrong interpreter | Call the environment's interpreter directly: `.venv/bin/python3` |
| Certificate errors when downloading DiffSpot | `prepare --system-trust` (keeps TLS verification on) |
| `OPENROUTER_API_KEY is not set` | Add it to `.env`; only Test 2 needs it |
| API run stopped with exit code 3 | Spending cap or credit reached: raise `--max-cost` or top up, then rerun the same command |
| Notebook data loaders hang on Windows | Set `NUM_WORKERS = 0` |
