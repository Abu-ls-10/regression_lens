"""Gradio API shared by the React playground and the standalone debug interface."""

import threading


def build(service):
    import gradio as gr

    gpu_lock = threading.Lock()

    def gpu_infer(images, pair_id, model_id):
        return service.predict_images(images, pair_id, model_id)

    if service.runtime == "zerogpu":
        import spaces

        # Model placement happens under ZeroGPU's startup CUDA emulation.
        for model_id in service.profiles:
            if service.availability(model_id) is None:
                try:
                    service.load(model_id)
                except Exception as error:
                    import logging

                    logging.getLogger(__name__).exception(
                        "Model initialization failed: %s", model_id
                    )
                    service.load_errors[model_id] = (
                        f"Model initialization failed ({type(error).__name__}); "
                        "check its checkpoint and configuration, then restart"
                    )
        gpu_infer = spaces.GPU(duration=60)(gpu_infer)

    def infer(pair_id, model_id, request: gr.Request):
        try:
            pair = service.pair(pair_id, request.session_hash)
            with gpu_lock:
                result = gpu_infer(pair["images"], pair_id, model_id)
        except ValueError as error:
            raise gr.Error(str(error)) from None
        # ZeroGPU executes in a worker. Retain the returned evidence in the
        # Gradio process so a subsequent CPU-only Kimi call can retrieve it.
        service.remember(result, request.session_hash)
        return result

    def prepare(a, b, request: gr.Request):
        try:
            return service.prepare(a, b, request.session_hash)
        except ValueError as error:
            raise gr.Error(str(error)) from None

    def capture_page(url, width, height):
        if (
            not getattr(service, "allow_capture", False)
            or service.runtime != "private-space"
        ):
            raise gr.Error("Website capture is disabled on this service")
        from .capture import capture

        try:
            return capture(url, width, height)
        except (ValueError, OSError) as error:
            raise gr.Error(str(error)) from None

    def verify(pair_id, prediction_id, code, request: gr.Request):
        if not getattr(service, "allow_verification", True):
            raise gr.Error("Paid verification is disabled on this service")
        from .verification import verify_one
        import urllib.error

        try:
            if callable(getattr(service, "verify_remote", None)):
                return service.verify_remote(
                    pair_id, prediction_id, code, request.session_hash
                )
            return verify_one(
                service, pair_id, prediction_id, code, request.session_hash
            )
        except ValueError as error:
            raise gr.Error(str(error)) from None
        except urllib.error.HTTPError as error:
            raise gr.Error(
                f"Verification provider returned HTTP {error.code}; detector results are preserved."
            ) from None
        except (urllib.error.URLError, TimeoutError):
            raise gr.Error(
                "Verification provider is unavailable; detector results are preserved."
            ) from None

    with gr.Blocks(
        title="Regression Lens · inference", delete_cache=(600, 3600)
    ) as demo:
        gr.Markdown(
            "# Regression Lens — inference console\nFour trained adapters. Install frozen checkpoint bundles to enable them. Scores are model-specific; a predicted difference is not a guaranteed unintended regression."
        )
        info = gr.JSON(value=service.capabilities())
        gr.Button("Refresh capabilities").click(
            service.capabilities, outputs=info, api_name="capabilities"
        )
        with gr.Row():
            expected = gr.File(
                label="Expected PNG / JPEG", file_types=[".png", ".jpg", ".jpeg"]
            )
            actual = gr.File(
                label="Actual PNG / JPEG", file_types=[".png", ".jpg", ".jpeg"]
            )
        prepared = gr.JSON()
        pair = gr.Textbox(label="Pair ID")
        gr.Button("Prepare pair").click(
            prepare, [expected, actual], prepared, api_name="prepare_pair"
        )
        with gr.Accordion("Local website capture", open=False):
            capture_url = gr.Textbox(label="Public HTTPS URL")
            capture_width = gr.Number(value=1280, label="Viewport width")
            capture_height = gr.Number(value=800, label="Viewport height")
            gr.Button("Capture website").click(
                capture_page,
                [capture_url, capture_width, capture_height],
                gr.JSON(),
                api_name="capture_page",
                concurrency_id="capture",
                concurrency_limit=1,
            )
        model = gr.Dropdown(choices=list(service.profiles), value="dino", label="Model")
        result = gr.JSON()
        gr.Button("Predict").click(
            infer,
            [pair, model],
            result,
            api_name="predict_one",
            concurrency_id="gpu",
            concurrency_limit=1,
        )
        gr.Markdown(
            "Kimi is optional and paid. Selected images and crops are sent to OpenRouter. No ground truth is available for arbitrary uploads."
        )
        pid = gr.Textbox(label="Prediction ID")
        code = gr.Textbox(label="Demo access code", type="password")
        gr.Button("Verify with Kimi").click(
            verify,
            [pair, pid, code],
            gr.JSON(),
            api_name="verify_one",
            concurrency_id="vlm",
            concurrency_limit=1,
        )
    return demo.queue(max_size=8, default_concurrency_limit=1)
