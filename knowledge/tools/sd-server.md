---
title: stable-diffusion.cpp (sd-server)
slug: sd-server
role: Engine · images
tagline: Diffusion inference on ggml, so image models share the same quantised-file habit as text ones.
repo: https://github.com/leejet/stable-diffusion.cpp
fleet:
  inference_contains: sd-server
order: 5
---

## What it is

stable-diffusion.cpp is the diffusion equivalent of llama.cpp: the same ggml tensor library, the same
GGUF container, the same portability across CUDA, Metal, Vulkan and CPU. `sd-server` is its HTTP
front end, and it deliberately speaks two dialects — an Automatic1111-compatible
`/sdapi/v1/txt2img` and an OpenAI-style `/v1/images/generations` — so existing clients keep working.

FLUX-family models arrive as a diffusion backbone plus separate text encoders (CLIP-L, T5-XXL, or a
quantised LLM encoder such as Mistral-Small), a VAE, and sometimes a vision projector for the encoder.
Each is its own `--` flag on the command line, which makes the entries wordy but explicit about what
is loaded.

## Where it shows up here

Several entries on the RTX PRO 5000 for FLUX.2 (dev, klein, and an NSFW variant) and Qwen-Image
generation and editing. They are gateway entries like any other model: same TTL, same health check,
same port discipline — which means a text request and an image request can coexist behind one
llama-swap port without special-casing the client.

## What to know before adopting

- **VRAM is dominated by the encoder, not the sampler.** Swapping a 24B LLM text encoder for a
  quantised GGUF is usually the difference between fitting and not fitting.
- **The two APIs are not feature-identical.** Parameters that exist on one surface may not be honoured
  on the other; pick one and keep clients on it.
- **Quantisation hurts differently.** Image quality degrades through artefacts (banding, plastic
  texture) rather than as a perplexity number, so the only honest test is looking at output.
- **No batching.** Unlike an LLM server there is no continuous batching to hide latency — concurrency
  here is memory pressure.
