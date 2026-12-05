---
title: vLLM
slug: vllm
role: Engine
tagline: Throughput-first Python serving with PagedAttention, continuous batching and an OpenAI API.
repo: https://github.com/vllm-project/vllm
docs: https://docs.vllm.ai
fleet:
  engine: vllm
order: 3
---

## What it is

vLLM is a Python serving engine built around PagedAttention: the KV cache is allocated in blocks, like
virtual memory, so sequences that grow at different rates do not each reserve their maximum length.
With continuous batching — new requests join the running batch instead of waiting for it to drain — it
serves many concurrent users per GPU far better than a single-sequence engine does.

It exposes an OpenAI-compatible server, supports tensor parallelism across GPUs, prefix caching,
quantised weights (AWQ, GPTQ, FP8 and friends) and speculative decoding. On Intel GPUs it runs through
the XPU path, which is where the one vLLM entry in this fleet lives.

## Where it shows up here

Two entries: a GPTQ INT4 Qwen3.8 27B on the Arc B70 and its CUDA sibling on the RTX PRO 5000. Both
exist to answer a specific question — whether the same weights at the same context are faster under
vLLM than under llama.cpp on that card. On the Arc the answer was a 2–2.8x decode advantage at long
context, which is why the entry stayed.

## What to know before adopting

- **It is heavier.** Startup takes tens of seconds and pre-allocates a KV pool sized by
  `--gpu-memory-utilization`. A gateway TTL measured in minutes, not seconds, is the right pairing.
- **Throughput and latency are different goals.** Continuous batching maximises tokens per second
  across users; a single interactive request can be slower than on llama.cpp.
- **Quantisation support is narrower than GGUF.** GPTQ/AWQ/FP8 checkpoints, not the K-quant zoo: you
  often serve a different artefact than the llama.cpp entry next to it, so compare like with like.
- **Backend maturity varies.** CUDA is the reference; XPU works but has rough edges — the notes on
  those cards exist because prefix caching and MTP interacted badly on one build.
