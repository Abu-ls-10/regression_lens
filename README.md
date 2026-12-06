# Regression Lens

**From visual change detection to plain-English webpage bug reports | CSC490**

[Open the web application](https://regression-lens.vercel.app/) ·
[Final report and Overleaf source](docs/reports/final/README.md) ·
[Documentation index](docs/README.md) · [Reproduce results](docs/guides/reproducing.md)

Screenshot-comparison tools flag every pixel that changes between two versions
of a page. But pixels aren't bugs. The same page in Chrome and Firefox differs by
hundreds of thousands of pixels with nothing wrong, while a button losing its
rounded corners changes only a few dozen pixels and is a real regression. QA
engineers end up with false alarms, missed subtle changes, and manual diagnosis.

Regression Lens studies a two-stage answer:

1. **A detector finds *where* the page changed.** It is trained to ignore harmless
   browser rendering differences. We built and compared four families: DINOv2/v3,
   UIClip/CLIP/SigLIP, ConvNeXt/SAM2 and FC-Siam-diff.
2. **A vision-language model says *what* changed.** Kimi K2.5 looks at the
   proposed region, accepts or rejects it, and describes the change in plain English.

We trained on pairs we generated from Design2Code webpages and tested, without
any tuning, on the external [DiffSpot](https://huggingface.co/datasets/tencent/DiffSpot)
benchmark (4,400 pairs) with its official scoring.

## Submission at a glance

| Deliverable | Where |
|---|---|
| **Final report** | [Overleaf source and supplied figures](docs/reports/final/README.md) |
| **Interactive application** | [regression-lens.vercel.app](https://regression-lens.vercel.app/) and [application setup](apps/README.md) |
| **Implementation** | Library: [`src/regression_lens/`](src/regression_lens). Command-line entry points: [`scripts/`](scripts). Training notebooks: [`notebooks/`](notebooks). Data generation: [`data/scripts/`](data/scripts) |
| **Setup and reproduction** | [`scripts/setup.sh`](scripts/setup.sh) / [`setup.ps1`](scripts/setup.ps1) (one command) and the step-by-step [reproduction guide](docs/guides/reproducing.md) |
| **Evaluation results** | DiffSpot, all four tracks: [shared report](docs/results/diffspot/README.md). Design2Code validation: [results index](docs/results/README.md) |
| **Findings and limitations** | [Research overview](docs/research/research-framing.md) and [constraints and lessons learned](docs/research/limitations-and-retrospective.md) |
| **Design decisions** | [Architecture](docs/design/architecture.md), [experiment protocol](docs/design/experiment-protocol.md), [decision records (ADRs)](docs/adr/README.md) |
| **Original proposal** | [Project report (PDF)](docs/reports/proposal/Regression_Lens_CSC490_Project_Report_Final_Illustrated.pdf) |

## Key findings

1. **Detectors must be shown harmless differences to learn to ignore them.** On
   Design2Code validation, DINOv2 separates regressions from browser noise with
   an AUROC of 0.08 untrained, 0.47 when trained without benign examples, and
   0.95 when trained with them (three seeds). UIClip shows the same pattern
   (0.49 without, 0.98–1.00 with).
2. **Finding a change transfers well to an unseen dataset; outlining it does not.**
   On DiffSpot, the detectors flag 87–100% of changed pairs and point inside the
   changed element up to 95% of the time. Their boxes still overlap the changed
   element poorly (mean IoU 0.16–0.22).
3. **Describing the change is the bottleneck.** With Kimi, 25–31% of changed
   pairs get a correct description (official overall accuracy 33–39%). Only 3–5%
   get both a correct description and a well-placed box. Most losses happen at
   the language-model stage: Kimi rejects boxes that are on target, or describes
   a visible side effect instead of the property that changed.
4. **For reference,** DiffSpot's published leaderboard reports 42.2% for Kimi
   K2.5 alone. That run used a different prompt and settings, so it is context
   rather than a matched comparison.

![Four detector families on DiffSpot](docs/results/diffspot/comparison.png)

| DiffSpot, all 4,400 pairs | DINOv2 B | SigLIP | SAM2 B | FC-Siam-diff |
|---|---:|---:|---:|---:|
| Test 1: changed pairs detected | 89.3% | 96.5% | 87.1% | 100.0% |
| Test 1: point inside the changed element | 95.4% | 89.5% | 33.8% | 86.5% |
| Test 2: official overall accuracy | 38.9% | 38.6% | 33.2% | 39.3% |
| Test 2: changed pairs correctly described | 31.1% | 30.7% | 24.6% | 31.5% |
| Correct description *and* box IoU ≥ 0.5 | 4.9% | 2.8% | n/a | 4.4% |

| Design2Code validation (1,033 pairs) | DINOv2 B | SigLIP ft4 | SAM2 B | FC-Siam-diff |
|---|---:|---:|---:|---:|
| AUROC, regression vs harmless browser difference | 0.949 | 1.000 | 0.992 | 0.725 |

Every pair is included. Identical pairs are answered correctly 100% of the time
by every track. Full metrics, what each one means and caveats are in the
[DiffSpot report](docs/results/diffspot/README.md) and the per-track reports linked there.

## Quick start

Needs Python 3.10 or later. No GPU, dataset or API key is needed for these two steps.

```bash
git clone https://github.com/realdevvora/csc490-project.git
cd csc490-project
bash scripts/setup.sh              # Windows: powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
bash scripts/verify_results.sh     # rebuilds the result tables and checks they match the committed ones
```

**Something not working?** `python3 scripts/sanity_check.py` checks each stage
on its own: environment, committed results, datasets, GPU and API key. It takes a
few seconds and prints the fix for whatever fails, so you never have to debug the
whole pipeline at once. Add `--d2c /path/to/d2c_v3` to check a dataset copy, or
`--online` to confirm the API key (free).

`setup.sh` creates `.venv/`, installs the package and runs the tests. Tests that
need optional model dependencies or live services may be skipped. Add extras for the later steps:
`bash scripts/setup.sh diffspot fc-siam` (profiles: `diffspot`, `fc-siam`,
`dino`, `uiclip`).

To get the data, retrain a detector, rerun the DiffSpot benchmark (about $8 of
API calls per track) or plug in your own model, follow the
[reproduction guide](docs/guides/reproducing.md).

## How the pipeline works

```text
expected + actual screenshots
        │
        ▼
detector (one of four families) ──▶ regression score, one proposed box, change type
        │                            └─ Test 1: detection and localization
        ▼
Kimi K2.5 sees both pages and the box ──▶ accept / reject + plain-English description
        │
        ▼
DiffSpot's official judge (gpt-oss-120b) ──▶ Test 2: is the description correct?
```

Kimi never sees labels or the true location, and it cannot move the box, only
keep or drop it. All four tracks share the same prompt, image crops, Kimi
settings and scorer, so the comparison is between complete pipelines.
Backbones, training budgets and box rules differ.

## Rules that keep results comparable

- **Fixed split.** [`data/splits/splits_85_15.json`](data/splits/splits_85_15.json):
  390 training and 69 validation Design2Code pages, with 25 excluded. All pairs
  from one page stay on the same side.
- **Labels.** An intentional visible CSS change is a regression, however small.
  Browser-to-browser differences and identical re-renders are separate negatives.
- **No tuning on DiffSpot.** Checkpoints and thresholds are frozen on Design2Code
  first, then every DiffSpot pair is run once
  ([ADR 0007](docs/adr/0007-frozen-full-diffspot-benchmark.md)).
- **One prediction format and one scorer.** See [prediction format](docs/design/prediction-format.md).
  An output a model doesn't produce counts as unavailable, not zero.

## Repository layout

```text
apps/                    React frontend, Gradio inference backend and local capture worker
src/regression_lens/     importable code: data loading, models, scoring, official DiffSpot evaluator
scripts/                 setup, training, prediction, Kimi/judge runners, scoring and figure commands
notebooks/               model notebooks (FC-Siam-diff, ConvNeXt/SAM2, DINO exploration, DiffSpot smoke test)
data/scripts/            Design2Code mutation and rendering notebooks
data/splits/             the committed page split (datasets themselves stay local)
configs/                 frozen-run templates and the shared Kimi prompt
docs/results/            curated metrics, predictions and figures for every track
docs/adr/                recorded decisions about labels, splits and evaluation
docs/reports/            final Overleaf report and original project proposal
docs/design/             architecture, data design and prediction/evaluation contracts
docs/guides/             reproduction, lab setup and DiffSpot walkthroughs
docs/application/        web app deployment, model handoff and GPU verification
docs/research/           research framing, experiment explanations and retrospective
docs/history/            integration audits and historical implementation notes
docs/                    documentation index, model directory, status and scope history
models/fc_siam_diff/     compatibility wrappers for earlier FC-Siam commands
tests/                   checks for shared contracts, scoring and model components
outputs/                 ignored: local runs, checkpoints and caches
```

## More documentation

- [Reproduction guide](docs/guides/reproducing.md): setup, data, training, benchmark, extending
- [Research overview](docs/research/research-framing.md): questions, contributions, related work
- [Constraints and lessons learned](docs/research/limitations-and-retrospective.md)
- [Model directory](docs/model-index.md) and [project status](docs/project-status.md)
- [DiffSpot workflow](docs/guides/diffspot-benchmark.md) and [smoke test](docs/guides/diffspot-smoke.md)
- [Data policy](data/README.md) and [data design](docs/design/data-design.md)
- [Lab setup](docs/guides/lab-setup.md): the shared GPU machine (always use `python3` there)
- [DINO student guide](docs/research/dino-experiments-explained.md)
- [Scope and history](docs/scope-and-roadmap.md) and [integration audit](docs/history/integration-audit.md)

## Team

Abuzar Ansari, Abdullah Safi, Zehao Fan, Dev Vora.

Open PRs into `main` and get at least one team review before merging. Record
changes to labels, splits, dataset roles or evaluation in an ADR. Keep datasets,
credentials, weights and local runs out of Git; curated metrics, figures and
small prediction files are versioned as evidence.

## Interactive research showcase

Try the deployed application at [regression-lens.vercel.app](https://regression-lens.vercel.app/).
It includes live screenshot comparison, recorded examples and benchmark results.
The React/Vite research site and Gradio inference service are documented in
[the application guide](docs/application/webapp.md). Live model readiness depends on installing
the original checkpoint bundles; no synthetic predictions are substituted.
