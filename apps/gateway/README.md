---
title: Regression Lens GPU gateway
sdk: gradio
sdk_version: 6.12.0
app_file: app.py
python_version: 3.10.13
---

CPU gateway for owner-sponsored inference through the existing Regression Lens
ZeroGPU Space. Visitors do not supply Hugging Face tokens. The upstream Space
retains the trained models and all Kimi spending controls.

Use **CPU Basic** for this Space. It does not load model weights or request GPU
hardware. The source package includes selected files from `src/` and the model
registry; never upload environment files or checkpoints.

Set `SPONSORED_HF_TOKEN` in **Space secrets**, with access to the upstream Space
and permission to read account billing usage for quota checks. A fine-grained
token restricted to these permissions is preferred. Never put it in Vercel's
`VITE_*` environment variables.

Mount a **private** bucket at `/usage`. The gateway refuses to start without a
mounted usage ledger. Run a single gateway replica; atomic file replacement and
OS locks protect reservations within that replica. Do not mount its ledger in a
second gateway instance.

Default limits are 100 model attempts per UTC day, eight per browser session per
day, four globally per rolling minute, and one running GPU request at a time.
One four-model comparison uses four attempts. Failures count because upstream
work may have begun. Repeating a completed model on the same prepared pair
reuses its saved result. Browser-session limits are a courtesy limit; sessions
can be reset. The global ledger and owner quota provide the shared bound.

Before every GPU call, the gateway reads current owner quota, rejects paid
overquota usage, and requires the upstream's 60-second allocation plus a
180-second reserve. It never purchases credits or enables paid hardware. This
is an application quota guard, not a provider billing cap: account activity in
other apps can race the check. Keep prepaid overage disabled/unfunded when a
strict zero-additional-spend policy is required. The application does not change
account billing settings.

The existing Kimi access code can be entered by visitors as before. Optionally
set `SPONSORED_KIMI_ACCESS_CODE` as a gateway secret to supply it server-side.
Kimi remains opt-in and executes on the original GPU Space's CPU process;
its original key cap and persistent attempt ledger remain authoritative.

Copy settings from the [configuration example](https://github.com/realdevvora/csc490-project/blob/main/apps/gateway/.env.example) into Space **Variables** and **Secrets**,
not a committed `.env` file. Package with
`python3 scripts/package_demo_gateway.py --out outputs/demo/gateway-package`.
Point Vercel's `VITE_GRADIO_URL` at the new gateway URL and redeploy after
checking the deployed capability, ownership, quota, and inference paths.
