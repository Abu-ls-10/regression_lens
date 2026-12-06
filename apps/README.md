# Application

The deployed application is available at
[regression-lens.vercel.app](https://regression-lens.vercel.app/).

| Component | Location | Role |
|---|---|---|
| Frontend | [web](web/README.md) | React/Vite research site and screenshot comparison interface, deployed on Vercel |
| Inference | [inference](inference/README.md) | Python/Gradio API for the four frozen detectors and optional Kimi explanations |
| Local capture | [capture/capture.mjs](capture/capture.mjs) | Playwright worker used by the local owner workflow |

The frontend connects to the Gradio URL in `VITE_GRADIO_URL`. Provider keys
belong in backend secrets. Public capture uses the browser tab picker.

Follow the [application guide](../docs/application/webapp.md) for deployment,
[model handoff](../docs/application/demo-model-handoff.md) to install trained
artifacts and [GPU verification](../docs/application/demo-gpu-verification.md)
to check the adapters.
