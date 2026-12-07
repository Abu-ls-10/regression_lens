# Owner-sponsored public GPU access

The public Playground can use the owner's Hugging Face quota through a CPU
gateway. Visitors do not supply a token. The original GPU Space retains all
four models, checkpoints and Kimi controls.

```mermaid
flowchart LR
  A[Public Playground] -->|Prepared screenshots| B[CPU gateway]
  B -->|Owner-authenticated requests| C[Existing ZeroGPU Space]
  B --> D[Private usage ledger]
  B -->|Read quota before inference| E[Hugging Face account quota]
  C -->|Optional verification| F[Kimi with existing limits]
```

## Deployment

- Gateway: [RegressionLens-Gateway](https://huggingface.co/spaces/Abu-ls-10/RegressionLens-Gateway)
- Frontend backend URL: `https://abu-ls-10-regressionlens-gateway.hf.space`
- Upstream: `Abu-ls-10/RegressionLens`
- Gateway hardware: **CPU Basic**, one replica.
- Private usage bucket: `Abu-ls-10/regression-lens-gpu-usage`, mounted at `/usage`.

Set Vercel's `VITE_GRADIO_URL` to the gateway URL for Production and Preview,
then redeploy. It remains a public endpoint value; never put an owner token in
`VITE_*` variables. The gateway's capabilities identify sponsored access, so
the Playground hides the visitor token form and shows shared limits.

The owner's HF token is stored as the gateway secret `SPONSORED_HF_TOKEN`.
The deployment command uses the current local HF login only when the explicit
`--sponsor-with-login-token` flag is supplied. Prefer replacing it with a
dedicated fine-grained token that permits the upstream Space and quota reads
(Billing: Read billing usage and payment method status). Secret changes do not
require modifying the source repository.

```bash
python3 scripts/package_demo_gateway.py --out outputs/demo/gateway-package
python3 scripts/deploy_demo_gateway.py --package outputs/demo/gateway-package --sponsor-with-login-token
```

The deployment helper validates the package, rejects credential-bearing files,
uses free CPU hardware, creates or reuses a private bucket, and writes a local
receipt without credentials. It refuses to overwrite an unrelated Space.
For redeployment, prepare a fresh package directory. Do not reset the usage
bucket to work around exhausted allowances.

## Limits and quota

Defaults are 100 model attempts per UTC day, eight per browser session per day,
four globally per rolling minute, and one running model call. An all-model
comparison uses four attempts. Failed calls count; cached completed predictions
on the same prepared pair do not. Uploads, capability checks and Kimi calls do
not consume a gateway GPU attempt. Kimi has its own existing limits.

The gateway checks quota before each inference, refuses paid overquota usage,
and keeps a three-minute reserve in addition to the upstream's maximum
60-second allocation. It blocks if quota cannot be read. The deployment does
not buy credits or activate paid hardware. This is not a hard dollar cap if
prepaid credits and unrelated owner activity are present: the quota read and
upstream allocation are separate operations. Keep provider overage unfunded or
disabled for a strict no-additional-spend configuration.

Hugging Face currently applies account quota to authenticated API requests;
quota reads require billing-read permission on a fine-grained token.
See [API quotas](https://huggingface.co/docs/hub/en/spaces-api-endpoints) and
[quota metadata](https://huggingface.co/docs/huggingface_hub/package_reference/hf_api#get_zero_gpu_quota).
The gateway pins its client version and prevents its nested client from
inheriting the visitor's `x-ip-token`, which would otherwise select the
visitor's quota instead of the sponsor's.

## Images, explanations and operations

Prepared screenshots and live predictions are temporary. Each browser session
has a separate upstream client. Pair and prediction ownership checks run before
forwarding; changing a supplied pair or prediction ID does not grant access to
another session. Uploaded files are removed from the gateway's temporary export
folder after upstream preparation. Session state expires after an hour. The
usage ledger stores hashed session identifiers, counts and timestamps, not
images, predictions or tokens. Browser sessions are not authenticated people,
so their limits are courtesy controls rather than robust identity checks.

Kimi requests use the same upstream session and are sent only when the visitor
requests verification. If `SPONSORED_KIMI_ACCESS_CODE` is set as a gateway secret,
the gateway supplies it; otherwise the existing code prompt remains. The
OpenRouter key and original Kimi ledger stay on the upstream service.

Set `SPONSORED_GPU_ENABLED=0` in gateway variables and restart to disable the
service. Quota, daily usage and rate-limit failures preserve completed results;
the recorded Benchmark remains available. Keep one gateway replica and one
writer for the ledger. Free CPU hardware can sleep, so first connection may
need a retry after startup. URL rendering remains on the local capture service.

## Verification on 2026-12-06

All four models completed inference through an anonymous gateway API client on
a small synthetic screenshot pair. The owner's quota decreased by about 4.7
GPU-seconds and paid overquota usage remained zero. Repeating the same prepared
pair/model returned the cached prediction without another reserved attempt.
Another session could not access that pair. The shared counter remained at
96 after a gateway rebuild, confirming persistence of the four test attempts.

A fresh anonymous browser then completed DINO inference through the Playground,
sent no visitor authentication header, and displayed the updated counter of
95 remaining attempts. No paid Kimi request was made during these checks.
These are deployment checks on synthetic inputs, not new benchmark results.
The backend demo suite passes 78 tests; the frontend passes 12 unit tests and
browser checks for sponsored access, counter refresh and quota recovery.
