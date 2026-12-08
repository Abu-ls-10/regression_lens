# Final project report

Read the [final report](Regression_Lens_Final_Report.pdf).

The report covers the dataset, four model families, training and inference,
Design2Code and DiffSpot evaluation, limitations, and team contributions.

## Source and compilation

The main document is [neurips_2026.tex](neurips_2026.tex), with references in
[references.bib](references.bib) and assets under [figures](figures).
The NeurIPS style file is included for compilation.

From this directory, with a LaTeX installation, run:

```bash
latexmk -pdf neurips_2026.tex
```

## Figure generation

From the repository root:

```bash
python3 scripts/build_final_report_figures.py --replay apps/web/public/demo
```

The figure builder uses committed evaluation results and local recorded-case
screenshots. Source fingerprints and example IDs are recorded in
`figures/data/report_figure_provenance.json`. It performs no training, inference
or paid API calls. Regeneration overwrites generated figures and the shared
metrics table; review changes against the report before replacing these assets.

See the [documentation index](../../README.md) for implementation and evaluation
details, or explore the [web application](https://regression-lens.vercel.app/).
