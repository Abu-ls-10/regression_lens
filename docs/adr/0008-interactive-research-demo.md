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

## Private pilot clarification (2026-12-05)

Private owner testing may use all four installed team checkpoints. The public
FC-Siam licensing question does not require a teammate approval before this
private test. Pilot manifests mark selected tracks with hosting_scope=private-pilot;
the uploader verifies private Space visibility before committing that manifest.
This scope is not a public hosting grant. Public packaging retains its permission
record requirement. Upstream attribution remains intact.

A loopback-only local Gradio bridge may authenticate to the private Space with
the owner's locally cached token for React acceptance testing. It must not be
deployed publicly, share owner quota with visitors or put the token in browser
configuration. Public visitor requests will still use the direct Space path.
The bridge keeps paid verification disabled and preserves original-pixel geometry.

## Local URL capture pilot (2026-12-05)

The owner bridge may explicitly enable HTTPS viewport capture with --enable-capture.
The hosted Space keeps capture disabled. The local worker uses a fresh sandboxed
Chromium/Edge profile with no personal cookies or API credentials, blocks service
workers/downloads/WebSockets, and routes HTTPS through a bounded loopback proxy.
Every TLS tunnel resolves and validates public addresses and connects to a checked
IP, including subsequent resource/redirect connections. Ports other than 443 and
local/private/reserved destinations are refused. System DNS failure may use the
TLS-verified Cloudflare DNS JSON endpoint; answers undergo the same IP checks.

This is an owner-only local pilot, not a public multi-tenant browser service.
Public capture still requires a container/network isolation review and hosted
abuse/resource controls. The worker is time-bounded and terminates its owned
browser process family on timeout. Captures use the expected image's native
viewport dimensions, DPR 1, explicit locale/timezone and viewport-only framing;
metadata is exported with the pair. Rendering alignment is not guaranteed across
different source devices, fonts, scroll positions or dynamic application states.

## Optional local Kimi test

The owner bridge defaults to paid verification disabled, even when its parent
shell contains a key. An explicit --enable-verification launch may enable the
existing frozen Kimi recipe locally. Startup prompts privately if no key is in
the environment and checks the provider's cumulative limit (at most US$0.10),
no-reset policy and remaining allowance before serving. Startup sends no images
or completion request. The provider key stays in process memory; only a local
demo access code and persistent two-attempt ledger use ignored files. Existing
ledger counts survive restarts. Individual UI verification remains an explicit
action; detector evidence stays separate from acceptance/description output.
No Space secret or public visitor billing policy is established by this pilot.

### Owner UI simplification

The local owner bridge does not require a separate Kimi access code. Its
loopback-only binding, private-Space owner login and explicit verification launch
remain. Provider budget and persistent global/session/rate limits still apply.
Other services retain the existing access-code default; public billing/access
policy remains a separate deployment decision. The backend env example excludes
unneeded public FC-Siam permission and Hub artifact settings.

The local demo environment now accepts a US$10 provider key cap and permits
20 total attempts and four per session. The rolling limit is four attempts
per minute. The provider key must have a cumulative limit with no reset.

## Public release candidate

The public frontend connects directly to an HTTPS inference endpoint through
Gradio. The public package supplies DINO, SigLIP and SAM2 for release review and
keeps FC-Siam visible in benchmark results. Its source and checkpoint stay
out of the public package while its hosting terms are unresolved.

For public capture, visitors choose a tab using the browser's share picker.
The browser takes one still frame, stops sharing and previews the image before
inference. The public server receives only the image submitted for inference.
The local owner bridge continues to offer automatic URL capture.

Sponsored verification is an optional invitation feature. Enable it with a
server key, a visitor code, and a usage ledger. Provider and app caps apply to
the shared allowance. The public detector build disables sponsored Kimi by
default. Production frontend builds omit the local replay directory. An explicit
approved list controls which replay cases and original images can be packaged.

### Four-model launch

The project owner authorizes assuming FC-Siam use is approved for this release.
With --public-fc-siam, the package includes its existing attributed
implementation and frozen checkpoint. The public Playground follows backend
capabilities. The existing Space can be reused for Protected hosting after
private staging checks. No change to benchmark protocol, weights or thresholds
is required.
