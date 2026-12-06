# Final project report

This directory contains the revised final report, based on the supplied
`CSC490_Final_Report.zip`. The initial import is retained in Git history.

Read [the compiled report](Regression_Lens_Final_Report.pdf). The main text is
eight pages, followed by references and self-contained appendices.

Open [neurips_2026.tex](neurips_2026.tex) as the main document in Overleaf.
The bibliography is [references.bib](references.bib), and the figures and
their supplied supporting data are under [figures](figures).

The revision balances all four model tracks, explains training objectives and
evaluation denominators, and adds a shared qualitative comparison and complete
external metrics. Detailed FC-Siam diagnostics remain in the appendices.
The unsupported SAM2 joint-metric upper bound has been removed. Missing joint
results are labelled unavailable.

The supplied checklist, style file, original instructions template and original
figures are retained. Some original figures are superseded in the report by
the regenerated four-model comparisons.

To compile locally from this directory with a LaTeX installation, run

```bash
latexmk -pdf neurips_2026.tex
```

From the repository root, regenerate the additional figures and metric table
from committed results and the existing local recorded-case bundle.

```bash
python3 scripts/build_final_report_figures.py --replay apps/web/public/demo
```

The comparison and complete metric table use
`docs/results/diffspot/comparison.json`. Qualitative examples use saved outputs
from the fixed replay and require its local screenshots. Source fingerprints
and selected pair IDs are recorded in `figures/data/report_figure_provenance.json`.
No inference, training or paid API call is performed by this figure builder.

The implementation, evaluation records and demonstration are accessible from
the [repository documentation index](../../README.md) and
[deployed application](https://regression-lens.vercel.app/).
