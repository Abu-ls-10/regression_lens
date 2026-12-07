# ADR 0009: Owner-sponsored GPU access for the public Playground

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** [ADR 0008](0008-interactive-research-demo.md), [gateway setup](../application/sponsored-gpu.md)

## Context

The static Vercel frontend called the ZeroGPU Space directly. Anonymous users
received a small shared quota, while the owner's PRO allowance applied only to
authenticated owner requests. Requiring visitors to supply personal tokens adds
friction to a course demonstration. Embedding the owner's token in browser code
would expose account access.

## Decision

Add a separate CPU Basic Gradio gateway. It holds the owner token as a server
secret and authenticates upstream requests to the existing GPU Space. It does
not load model weights, change checkpoints or alter benchmark evaluation.
Explicitly avoid forwarding visitor ZeroGPU identity headers; the request is
intentionally funded by the owner. Keep independent upstream sessions for each
browser session so image ownership and Kimi limits remain separate.

Reserve attempts in a private mounted ledger before calls: 100 model attempts
per UTC day, eight per browser session per day, and four per rolling minute
globally. Serialize model work and cache completed results for each prepared
pair. Failed calls consume an attempt. The gateway requires a writable mounted
volume and a single replica; a missing or invalid ledger fails closed.

Read owner quota before every model call. Require the upstream's 60-second
allocation plus a 180-second reserve, and reject access once paid overquota
usage is reported. Do not purchase credits, enable paid hardware or modify
account billing settings. Quota checks are not an atomic provider billing cap:
other uses of the owner account can race them. A strict zero-overage deployment
must additionally keep prepaid overage unfunded/disabled at the provider.

Forward optional Kimi verification to the existing service. Keep its original
key budget, persistent attempts ledger and access-code policy. The gateway
does not need the OpenRouter key. An optional server secret can supply the
existing Kimi invitation code; otherwise visitors enter it as before.

## Consequences

Visitors need no Hugging Face account for sponsored inference. They share a
finite allowance and can inspect recorded benchmarks when live work is paused.
Session limits can be reset by starting a new session; the global ledger and
provider quota are the shared controls. Public capability responses expose
usage limits, not credentials or exact owner account quota. Two services must
be maintained, and free CPU sleep/cold starts can affect availability. The
existing direct backend remains available as an explicitly configured fallback.
