---
title: Regression Lens inference
sdk: gradio
sdk_version: 6.12.0
app_file: app.py
python_version: 3.10.13
---

Four-model inference backend for the Regression Lens research showcase.
Select ZeroGPU only after checking eligibility and running the deployment pilot.
No paid hardware is required or automatically provisioned.

The deployment package must include `src/`, `configs/`, `scripts/diffspot_kimi.py`,
`scripts/openrouter.py`, and `pyproject.toml` at the Space root. Install exact
checkpoint bundles and set `DEMO_MODEL_MANIFEST` to their configuration.
FC-Siam public deployment additionally requires documented hosting permission
and `FC_SIAM_PUBLIC_PERMISSION=confirmed`. No permission is implied by this flag.
