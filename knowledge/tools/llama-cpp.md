---
title: llama.cpp
slug: llama-cpp
role: Engine
tagline: GGUF inference in C/C++, with one codebase behind CUDA, Metal, SYCL, Vulkan and CPU.
repo: https://github.com/ggml-org/llama.cpp
docs: https://github.com/ggml-org/llama.cpp/tree/master/docs
fleet:
  engine: llamacpp
order: 1
---

## What it is

llama.cpp is a C/C++ inference engine built on ggml, a tensor library that targets whatever SIMD or
matrix hardware the machine has. Weights live in GGUF files — one container holding the tensors, the
tokenizer, the chat template and the metadata the runtime needs. The project ships `llama-server`, an
HTTP server that speaks the OpenAI chat-completions API, which is what makes it interchangeable with
everything else in this stack.

The reason it dominates self-hosting is breadth. The same binary family runs on NVIDIA (CUDA), AMD
(HIP), Intel GPUs (SYCL), Apple silicon (Metal) and plain CPU, and a quantised model is a file you can
copy between them. That portability is exactly why the cards in this repository can compare a 32 GB
Intel card with a 48 GB NVIDIA one and an Apple laptop using the same entries.

## Where it shows up here

It is the engine behind most of the catalogue: dense models, MoE models, vision models, and the
speculative-decoding entries that mix MTP heads with n-gram drafting. Every flag these servers pass is
collected on the [flag reference](/flags/), with the values each entry used.

## What to know before adopting

- **Quantisation is a policy, not a default.** Q4_K_M is a fine starting point; Q8_0 and BF16 are
  cheap quality wins if VRAM allows, and low-bit K/IQ quants buy context at a real quality cost on
  small models. The cards record which quant and why.
- **Prefill and decode are separate problems.** Long prompts are dominated by prompt processing;
  long generations by decode. A flag that helps one can hurt the other, so both numbers belong in the
  same table.
- **KV cache dtype is a real lever.** At 100k+ tokens, going from F16 to q8_0 KV halves cache memory
  and costs a small decode speed delta; below ~30k tokens it rarely matters.
- **Backend coverage is uneven.** A kernel tuned for CUDA may be missing on SYCL or Metal entirely —
  which is where most of the upstream work on this site comes from.
