---
title: MLX and mlx-lm
slug: mlx
role: Engine
tagline: Apple's array framework, with a language-model runtime that keeps everything on unified memory.
repo: https://github.com/ml-explore/mlx
docs: https://github.com/ml-explore/mlx-lm
fleet:
  engine: mlx
order: 4
---

## What it is

MLX is Apple's NumPy-shaped array framework for Apple silicon. Its defining property is unified
memory: the CPU and GPU address the same pool, so a model does not have to be copied into VRAM before
it can run — the practical ceiling is how much memory the machine has, and how much of it the OS will
let go.

`mlx-lm` is the language-model layer: loading, quantising (4-bit and 8-bit group quantisation),
generation, LoRA fine-tuning and a small OpenAI-compatible server. On a laptop it is often the
fastest path to running a model larger than a discrete GPU's VRAM would allow.

## Where it shows up here

Three entries on the M4 Max, all 8-bit group quantisation (group size 64), alongside the same model
families as Q8_0 GGUF under llama.cpp Metal. That side-by-side is the point: same machine, same
weights family, two runtimes, and a card that says which one won for which workload.

## What to know before adopting

- **Unified memory is shared with the OS.** A 128 GB machine is not a 128 GB GPU; swap pressure shows
  up as latency cliffs rather than a clean out-of-memory error. Leave headroom.
- **Quantisation format is not GGUF.** MLX quants are their own artefacts. You cannot point a GGUF
  entry at an MLX directory, and quality/context behaviour differs from the K-quants.
- **The server is minimal.** Good enough for a gateway in front of it; fewer knobs than llama.cpp for
  KV dtype, batching and speculative decoding.
- **Apple-only.** The whole appeal is the hardware. If the models have to move to a CUDA box, the
  MLX entries do not follow.
