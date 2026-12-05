---
title: stable-diffusion.cpp (sd-server)
slug: sd-server
role: Engine · images
tagline: Diffusion on ggml, so image models are quantised files too.
repo: https://github.com/leejet/stable-diffusion.cpp
order: 5
fleet:
  inference_contains: sd-server
---

## What it is

The diffusion counterpart to llama.cpp: same ggml, same GGUF container, same portability across
CUDA, Metal, Vulkan and CPU. `sd-server` serves two dialects, an A1111-style `/sdapi/v1/txt2img` and
an OpenAI-style `/v1/images/generations`, so existing clients keep working.

## Why I run it

FLUX and Qwen-Image entries on the RTX PRO 5000. They are gateway entries like any other, so a text
request and an image request share one port without special-casing the client.

## Traps

- The text encoder dominates VRAM, not the sampler. A quantised GGUF encoder is usually the
  difference between fitting and not fitting.
- The two APIs are not feature-identical. Pick one and keep clients on it.
- Quantisation shows up as artefacts, banding and plastic texture, not as a perplexity number. Only
  looking at output tells you anything.
- No batching. Concurrency here is memory pressure.
