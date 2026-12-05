---
title: vLLM
slug: vllm
role: Engine
tagline: Throughput-first serving with PagedAttention and continuous batching.
repo: https://github.com/vllm-project/vllm
docs: https://docs.vllm.ai
order: 3
fleet:
  engine: vllm
---

## What it is

Python serving built around PagedAttention: KV cache in blocks, like virtual memory, so sequences
that grow at different rates do not each reserve their maximum length. Continuous batching lets new
requests join a running batch. It exposes an OpenAI-compatible server and supports tensor
parallelism, prefix caching and quantised checkpoints.

## Why I run it

Two entries exist to test one question: same weights, same context, is vLLM faster than llama.cpp on
that card. On the Arc B70 the answer was 2.07 to 2.84x decode at long context, so the entry stayed.

## Traps

- It is heavy. Startup takes tens of seconds and the KV pool is pre-allocated, so gateway TTLs of
  minutes, not seconds.
- Throughput and latency are different goals. Batching many users can make one interactive request
  slower.
- Quantisation support is narrower than GGUF. You often serve a different artefact than the
  llama.cpp entry beside it, so compare like with like.
- CUDA is the reference backend. XPU works and has rough edges; the notes on those cards exist
  because of one.
