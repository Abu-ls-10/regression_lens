# Models

Regression Lens evaluates four model families. Start with the
[model and experiment index](../docs/model-index.md) for implementations,
training workflows, selected configurations and results for every family.

Reusable model code lives in [`src/regression_lens/models/`](../src/regression_lens/models/README.md).
Training notebooks live in [`notebooks/`](../notebooks/README.md), inference
integration in [`src/regression_lens/demo/`](../src/regression_lens/demo/), and
evaluation records in [`docs/results/`](../docs/results/README.md).

## Legacy compatibility

The [`fc_siam_diff/`](fc_siam_diff/README.md) directory contains compatibility
wrappers for earlier FC-Siam imports and commands. It is not the inventory of
implemented models. The wrappers forward to the shared package and scripts;
they are retained so older notebooks and checkpoint workflows continue to work.

Add new implementations to the shared package and register their workflows in
the model index. Keep checkpoints and generated runs in ignored `outputs/`,
not in this directory.
