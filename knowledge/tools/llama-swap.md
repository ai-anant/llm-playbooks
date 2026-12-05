---
title: llama-swap
slug: llama-swap
role: Gateway
tagline: One OpenAI-compatible port in front of many engines, starting and stopping backends on demand.
repo: https://github.com/mostlygeek/llama-swap
fleet:
  gateway: true
order: 2
---

## What it is

llama-swap is a Go proxy that owns a port and a YAML file. Each entry in the file describes one model:
the command that starts its engine, a TTL, a health-check endpoint, optional pricing and capability
metadata. On the first request for a model the proxy starts that command, waits for the health check,
then forwards the request. When nothing has touched the model for `ttl` seconds it stops the process
and the VRAM goes back to the pool.

The value is that a machine with 32 GB of VRAM can serve twenty models that each need 20 GB. Only one
of them is resident at a time, and the client never learns that: it talks to one endpoint, with model
names, for all of them.

## Where it shows up here

Every entry in this catalogue is a llama-swap stanza. The per-rig pages carry the gateway settings
(health-check timeout, stats buffer, SQLite path) and the path macros that resolve inside each `cmd`.
The [catalogue](/models/) is the list of what this gateway serves.

## What to know before adopting

- **TTL is a latency decision.** Too short and every request pays a cold start; too long and a model
  you are not using holds VRAM hostage. This fleet sits at 600 seconds for llama.cpp entries and
  longer for engines with slow loads.
- **Macros keep the configs portable.** `${gguf-models}`, `${PORT}` and per-build binary macros mean
  the same stanza works on a machine with different paths — and it is why the cards can publish them
  with only host names redacted.
- **Groups are for mutual exclusion.** Two models that cannot coexist (different tensor-parallel
  layouts, for instance) belong in the same swap group so the gateway serialises them instead of
  letting the second start fail on out-of-memory.
- **It is not a scheduler.** No queueing fairness, no batching across models. If you need
  high-concurrency serving of one model, put vLLM behind it instead and keep llama-swap for the rest.
