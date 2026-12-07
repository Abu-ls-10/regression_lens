"""Deploy the packaged CPU gateway with server-only owner authentication."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def deploy(folder, space, bucket):
    from huggingface_hub import HfApi, get_token
    import requests

    token = get_token()
    if not token:
        raise ValueError("Log in to Hugging Face before deploying the gateway")
    api = HfApi(token=token)
    owner = api.whoami()["name"]
    if space.split("/")[0] != owner or bucket.split("/")[0] != owner:
        raise ValueError(
            "Gateway and private bucket must belong to the logged-in owner"
        )
    folder = Path(folder)
    required = {"README.md", "requirements.txt", "app.py", "configs/demo.models.json"}
    if any(not (folder / name).is_file() for name in required):
        raise ValueError("Package the gateway source before deploying")
    files = [p for p in folder.rglob("*") if p.is_file()]
    allowed = (
        required
        | {"src/regression_lens/__init__.py"}
        | {
            "src/regression_lens/demo/" + name
            for name in (
                "__init__.py",
                "gateway.py",
                "app.py",
                "service.py",
                "verification.py",
            )
        }
    )
    if {p.relative_to(folder).as_posix() for p in files} != allowed:
        raise ValueError("Gateway package contains unexpected or missing files")
    if any(token.encode() in path.read_bytes() for path in files):
        raise ValueError("Gateway package contains a credential; no upload was made")
    headers = {"Authorization": "Bearer " + token}
    quota = requests.get(
        "https://huggingface.co/api/spaces/zero-gpu/quota", headers=headers, timeout=20
    )
    quota.raise_for_status()
    if quota.json().get("current", 0) < 240 or quota.json().get("overquotaUsed", 0):
        raise ValueError("Included GPU quota is insufficient to activate sponsorship")
    exists = api.repo_exists(space, repo_type="space")
    if exists:
        if "src/regression_lens/demo/gateway.py" not in api.list_repo_files(
            space, repo_type="space"
        ):
            raise ValueError("Refusing to replace a Space that is not the gateway")
        runtime = api.get_space_runtime(space)
        if runtime.hardware not in (
            None,
            "cpu-basic",
        ) or runtime.requested_hardware not in (None, "cpu-basic"):
            raise ValueError("The gateway must use free CPU Basic hardware")
    else:
        api.create_repo(
            space,
            repo_type="space",
            space_sdk="gradio",
            private=False,
            space_hardware="cpu-basic",
        )
    response = requests.post(
        f"https://huggingface.co/api/buckets/{bucket}",
        headers=headers,
        json={"visibility": "private"},
        timeout=30,
    )
    if response.status_code != 409:
        response.raise_for_status()
    response = requests.get(
        f"https://huggingface.co/api/buckets/{bucket}", headers=headers, timeout=30
    )
    response.raise_for_status()
    value = response.json()
    if value.get("private") is not True and value.get("visibility") != "private":
        raise ValueError("The gateway usage bucket must be private")
    response = requests.put(
        f"https://huggingface.co/api/spaces/{space}/volumes",
        headers=headers,
        json={
            "volumes": [
                {
                    "type": "bucket",
                    "source": bucket,
                    "mountPath": "/usage",
                    "readOnly": False,
                }
            ]
        },
        timeout=30,
    )
    response.raise_for_status()
    api.add_space_secret(space, key="SPONSORED_HF_TOKEN", value=token)
    for key, value in {
        "SPONSORED_GPU_ENABLED": "1",
        "SPONSORED_GPU_SPACE": "Abu-ls-10/RegressionLens",
        "SPONSORED_GPU_LEDGER": "/usage/gpu-usage.json",
        "SPONSORED_GPU_DAILY_CALLS": "100",
        "SPONSORED_GPU_SESSION_CALLS": "8",
        "SPONSORED_GPU_CALLS_PER_MINUTE": "4",
        "SPONSORED_GPU_RESERVE_SECONDS": "180",
    }.items():
        api.add_space_variable(space, key=key, value=value)
    commit = api.upload_folder(
        folder_path=str(folder),
        repo_id=space,
        repo_type="space",
        commit_message="Deploy owner-sponsored CPU inference gateway",
    )
    return dict(
        space=space,
        bucket=bucket,
        hardware="cpu-basic",
        revision=commit.oid,
        frontend_url=f"https://{space.replace('/', '-').lower()}.hf.space",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--space", default="Abu-ls-10/RegressionLens-Gateway")
    parser.add_argument("--bucket", default="Abu-ls-10/regression-lens-gpu-usage")
    parser.add_argument(
        "--sponsor-with-login-token",
        action="store_true",
        help="Store the current HF login as a server-only Space secret for owner-funded calls",
    )
    args = parser.parse_args()
    if not args.sponsor_with_login_token:
        parser.error(
            "Explicit --sponsor-with-login-token is required to enable shared owner access"
        )
    # On Windows use the OS certificate store for the deployment API requests.
    if sys.platform == "win32":
        import truststore

        truststore.inject_into_ssl()
    result = deploy(args.package, args.space, args.bucket)
    path = ROOT / "outputs/demo/deployment/gateway-deployment.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("Gateway deployed:", result["frontend_url"])
    print("Deployment receipt:", path)
