import argparse
import os
from pathlib import Path


def main(*, public=False, public_fc_siam=False):
    # Keep public backbones in the ignored demo cache across local restarts.
    os.environ.setdefault(
        "HF_HUB_CACHE",
        str(Path(__file__).resolve().parents[3] / "outputs/demo/backbone_cache"),
    )
    p = argparse.ArgumentParser()
    p.add_argument(
        "--runtime",
        choices=["local", "zerogpu"],
        default=os.getenv("DEMO_RUNTIME", "local"),
    )
    p.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    p.add_argument("--manifest")
    p.add_argument("--port", type=int, default=7860)
    a = p.parse_args()
    if a.runtime == "zerogpu":
        import spaces  # must precede torch
    import torch
    from .service import Service
    from .app import build

    if os.getenv("DEMO_HUB_REPO"):
        from huggingface_hub import snapshot_download

        folder = snapshot_download(
            os.environ["DEMO_HUB_REPO"],
            revision=os.environ["DEMO_HUB_REVISION"],
            token=os.getenv("HF_MODEL_READ_TOKEN"),
        )
        a.manifest = str(Path(folder) / "manifest.json")
    device = (
        "cuda"
        if a.runtime == "zerogpu" or a.device == "auto" and torch.cuda.is_available()
        else ("cpu" if a.device == "auto" else a.device)
    )
    service = Service(
        a.manifest, a.runtime, device, public=public, public_fc_siam=public_fc_siam
    )
    protected = [str(service.manifest_path.parent.resolve())]
    protected.extend(
        str(Path(p["checkpoint"]).parent.resolve())
        for m in service.profiles
        if (p := service.artifacts(m)).get("checkpoint")
    )
    build(service).launch(
        server_name="0.0.0.0" if a.runtime == "zerogpu" else "127.0.0.1",
        server_port=a.port,
        max_file_size="10mb",
        blocked_paths=protected,
    )


if __name__ == "__main__":
    main()
