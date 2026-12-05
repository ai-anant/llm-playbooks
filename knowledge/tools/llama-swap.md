---
title: llama-swap
slug: llama-swap
role: Gateway
tagline: One port in front of many engines, starting and stopping them on demand.
repo: https://github.com/mostlygeek/llama-swap
order: 2
fleet:
  gateway: true
---

## What it is

A Go proxy that owns a port and a YAML file. Each entry names the command that starts one model, a
TTL and a health check. First request starts the backend and waits for health. After `ttl` idle
seconds the process is stopped and the VRAM comes back.

## Why I run it

A 32 GB card can serve twenty models that each want 20 GB, one at a time, behind one endpoint. Every
entry in [the catalogue](/models/) is a llama-swap stanza.

## Traps

- TTL is a latency decision. Too short and every request pays a cold start; too long and a model you
  are not using holds VRAM.
- Macros (`` ${gguf-models} ``, `` ${PORT} ``) keep stanzas portable between machines with different paths.
- Models that cannot coexist belong in the same group; the gateway serialises them instead of failing
  on memory.
- It is not a scheduler. One model at high concurrency belongs in vLLM, not here.
