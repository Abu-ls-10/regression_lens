"""Loopback-only owner bridge for testing a private Space from the React UI.

This is a local pilot tool, not a public proxy for sharing owner GPU quota.
"""

import argparse
import copy
import os
from pathlib import Path
import tempfile

from .service import Service


class PrivateSpaceService(Service):
    allow_verification = False
    require_access_code = False

    def __init__(
        self, client, upload_file, allow_capture=False, allow_verification=False
    ):
        super().__init__(runtime="private-space", device="cuda")
        self.remote, self.upload_file = client, upload_file
        self.allow_capture = allow_capture
        self.allow_verification = allow_verification

    def capabilities(self):
        value = copy.deepcopy(self.remote.predict(api_name="/capabilities"))
        value["runtime"] = "private-space"
        value["verification_configured"] = bool(
            self.allow_verification and os.getenv("OPENROUTER_API_KEY")
        )
        value["capture_available"] = self.allow_capture
        value["verification_requires_code"] = False
        return value

    def predict_images(self, images, pair_id, model_id):
        # The app serializes inference, so all selected models can reuse the
        # upload associated with this local pair for its existing lifetime.
        local = self.pairs.get(pair_id)
        remote_pair_id = local.get("remote_pair_id") if local else None
        if remote_pair_id is None:
            with tempfile.TemporaryDirectory(
                prefix="regression-lens-private-"
            ) as folder:
                paths = [Path(folder) / name for name in ("expected.png", "actual.png")]
                for image, path in zip(images, paths):
                    image.save(path, format="PNG")
                prepared = self.remote.predict(
                    *(self.upload_file(str(path)) for path in paths),
                    api_name="/prepare_pair",
                )
            remote_pair_id = prepared["pair_id"]
            if local is not None:
                local["remote_pair_id"] = remote_pair_id
        result = self.remote.predict(remote_pair_id, model_id, api_name="/predict_one")
        result = copy.deepcopy(result)
        result["pair_id"] = pair_id
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--space", default="Abu-ls-10/RegressionLens")
    parser.add_argument(
        "--env-file",
        type=Path,
        default=Path(__file__).resolve().parents[3] / "apps/inference/.env",
    )
    parser.add_argument("--port", type=int, default=7864)
    parser.add_argument(
        "--enable-capture",
        action="store_true",
        help="Enable owner-only local HTTPS capture",
    )
    parser.add_argument(
        "--enable-verification",
        action="store_true",
        help="Prompt for a capped key and enable the two-attempt local Kimi test",
    )
    args = parser.parse_args()
    if args.env_file.is_file():
        from dotenv import load_dotenv

        load_dotenv(args.env_file, override=False)
    import socket

    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1", args.port))
        except OSError:
            parser.error(
                f"Local port {args.port} is in use; stop the existing bridge first or select --port"
            )
    from huggingface_hub import HfApi, get_token
    from gradio_client import Client, handle_file
    from .app import build

    token = get_token()
    if not token:
        raise ValueError("Log in locally to access the private Space")
    info = HfApi(token=token).space_info(args.space)
    if not info.private:
        raise ValueError("This owner bridge is only for a private Space pilot")
    if args.enable_verification:
        from .verification import configure_local_verification
        import urllib.error

        try:
            code_path, metadata = configure_local_verification(require_code=False)
        except ValueError as error:
            parser.error(str(error))
        except urllib.error.HTTPError as error:
            parser.error(
                f"OpenRouter key check returned HTTP {error.code}; verify the key and account access"
            )
        except urllib.error.URLError:
            parser.error(
                "OpenRouter key check could not connect; no completion was requested"
            )
        print(
            f"Key budget accepted. Remaining allowance: US${metadata['limit_remaining']:g}"
        )
        print("No additional access code is needed for this local owner-only bridge.")
        print(
            f"At most {os.environ['DEMO_MAX_VERIFICATION_CALLS']} total paid attempts; screenshots are sent only after clicking Verify in the UI."
        )
    service = PrivateSpaceService(
        Client(args.space, token=token, verbose=False),
        handle_file,
        args.enable_capture,
        args.enable_verification,
    )
    app = build(service)
    # Paid verification requires explicit launch and UI opt-in.
    app.launch(
        server_name="127.0.0.1",
        server_port=args.port,
        share=False,
        max_file_size="10mb",
        blocked_paths=[str(service.manifest_path.parent.resolve())],
    )


if __name__ == "__main__":
    main()
