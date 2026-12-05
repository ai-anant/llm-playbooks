---
title: MLX and mlx-lm
slug: mlx
role: Engine
tagline: Apple's array framework, with a language-model runtime on unified memory.
repo: https://github.com/ml-explore/mlx
docs: https://github.com/ml-explore/mlx-lm
order: 4
fleet:
  engine: mlx
---

## What it is

Apple's NumPy-shaped array framework for Apple silicon. The CPU and GPU address the same pool, so a
model does not have to be copied into VRAM first. `mlx-lm` adds loading, group quantisation,
generation, LoRA fine-tuning and a small OpenAI-compatible server.

## Why I run it

Three entries on the M4 Max, all 8-bit group quantisation, next to the same model families as Q8_0
GGUF under llama.cpp Metal. Same machine, two runtimes, and a card that says which one won.

## Traps

- Unified memory is shared with the OS. On a 128 GB machine, swap pressure shows up as a latency
  cliff rather than a clean out-of-memory error. Leave headroom.
- MLX quants are their own artefacts. A GGUF path does not point at them, and quality and context
  behaviour differ from the K-quants.
- The server is minimal: fewer knobs for KV dtype, batching and speculation than llama.cpp.
- Apple only. If the model has to move to a CUDA box, these entries do not follow.
