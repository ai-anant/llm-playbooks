---
title: llama-bench
slug: llama-bench
role: Measurement
tagline: The binary behind every tg and pp number on this site.
repo: https://github.com/ggml-org/llama.cpp/tree/master/tools/llama-bench
order: 6
count_label: every number here
---

## What it is

Ships with llama.cpp. Loads a GGUF, runs a fixed matrix of prompt-processing and generation passes,
and prints `pp` and `tg` rows per configuration. `-p` prompt tokens, `-n` generation tokens, `-d`
cache depth, `-r` repetitions, `-ngl` offload. `-o md` gives the markdown table I paste into a card.

## Why I use it

Every `pp` and `tg` value in this catalogue came from it, including the deep-context rows that walk
the cache to about 98% of `-c`. It compares builds and flags on one machine with everything else held
constant.

## Traps

- Depth changes the answer. A decode number without a depth is not a fact about the model.
- It under-reports MoE prefill. Real routing gets locality that a synthetic prompt does not.
- Laptops throttle. One run is a best case; take several and look at the spread.
- Never mix it with HTTP-gateway timings. Those include tokenisation, queueing and detokenisation.
