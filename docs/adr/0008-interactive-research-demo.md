# ADR 0008: Interactive research showcase

- Status: Accepted for implementation; public release has outstanding gates
- Date: 2026-12-04

Build a static React research site and a separate Gradio inference service.
All four selected model families are required for the live release. Reuse frozen
checkpoints, thresholds and recipes without retraining. Model adapters expose
original-pixel geometry and retain model-specific fields.

Use direct browser-to-Gradio calls. ZeroGPU is the preferred free deployment,
subject to account eligibility, dependency compatibility, numerical parity and
measured memory/runtime. No paid infrastructure is authorized. Sequential GPU
calls deliver partial results; optional Kimi runs separately with explicit opt-in
and a provider-capped key. No database or application accounts are introduced.

Benchmark replay contains recorded outputs and requires no inference or API
calls. Missing peer artifacts stay unavailable. Full-benchmark scores are not
recomputed over the showcase subset. Design2Code nuisance examples must remain
distinct from DiffSpot identical controls. ADR 0007 remains unchanged.

The current upstream FC-Siam licensing limitation must be clarified before its
public hosting. Readiness must not be simulated when checkpoints are absent.
URL capture stays disabled until browser isolation and SSRF protections are
validated. Screenshot-pair uploads and all four real adapters take priority.
