---
title: llama-bench
slug: llama-bench
role: Measurement
tagline: The benchmark binary that produced every tg and pp number on this site.
repo: https://github.com/ggml-org/llama.cpp/tree/master/tools/llama-bench
order: 6
count_label: "every number here"
---

## What it is

`llama-bench` ships with llama.cpp. It loads a GGUF, runs a fixed matrix of prompt-processing and
token-generation passes, and prints a table: `pp` (prompt processing, tokens/sec) and `tg` (token
generation, tokens/sec), per configuration, per backend. `-p` sets prompt tokens, `-n` generation
tokens, `-d` the KV-cache depth to prime before measuring, `-r` the repetition count, `-ngl` the
offload level. Add `-o md` and you get the markdown table that the cards in this repository are
pasted from.

It is the right tool for one job: comparing builds and flags on the same machine with everything else
held constant. It is not a load test — there is no concurrency, no queueing, no HTTP.

## Where it shows up here

Every `pp` and `tg` value in this catalogue came from it, including the deep-context `@max` rows,
which walk the cache to roughly 98% of the configured window before measuring. The
[benchmark tables](/benchmarks/) keep the shallow and deep numbers side by side, and
[method](/method/) records the build and date each row was taken.

## What to know before adopting

- **Depth changes the answer.** On a static-KV backend decode slows as the cache fills; a number
  without a depth is not a fact about the model.
- **It under-reports MoE prefill.** Expert routing in a real serving path benefits from locality that
  llama-bench's synthetic prompt does not reproduce, so a serving-path `pp` can be better than the
  bench row.
- **Repetition count matters on laptops.** Thermal throttling turns a single run into a best-case
  number; take several and compare the spread.
- **Never mix it with gateway timings.** HTTP measurements include tokenisation, queueing and
  detokenisation. Both are useful; they are not the same axis.
