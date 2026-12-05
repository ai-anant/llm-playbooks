---
title: llama.cpp
slug: llama-cpp
role: Engine
tagline: C/C++ inference on ggml, one codebase across CUDA, Metal, SYCL and CPU.
repo: https://github.com/ggml-org/llama.cpp
docs: https://github.com/ggml-org/llama.cpp/tree/master/docs
order: 1
fleet:
  engine: llamacpp
---

## What it is

C/C++ inference on ggml, weights in GGUF. One codebase covers CUDA, HIP, SYCL, Metal, Vulkan and
CPU. `llama-server` speaks the OpenAI chat API, which is why engines can
be swapped behind one gateway.

## Why I run it

It is the engine under most of my cards: dense, MoE, vision, and the speculative entries that mix MTP
heads with n-gram drafting. The flags I pass are on the [flag reference](/flags/).

## Traps

- Q4_K_M is a starting point, not a policy. Q8_0 and BF16 are cheap quality if VRAM allows.
- Prefill and decode are separate problems. A flag that helps one can hurt the other, so I keep both
  numbers on the card.
- KV dtype starts to matter past about 100k tokens. Below 30k it rarely does.
- Coverage is uneven. A kernel tuned for CUDA may be missing on SYCL, which is where most of my
  upstream work came from.
