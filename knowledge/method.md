---
title: Method
slug: method
tagline: Where the numbers come from, and what they do not say.
eyebrow: method
---

A card is only useful if the number on it can be reproduced. That rules out vendor slides, single
laptop runs and "feels fast" notes.

## Provenance

- Configs are the deployed files, checked against the running servers. Hostnames and local usernames
  are the only edits: `the Arc B70 box`, `the RTX PRO 5000 box`, `~/`.
- Weights and engines are pinned. An entry records the GGUF path and, where it matters, the build and
  commit (`fleet-stable-20261021 @ 458f4d672`). A number without a build is a number about something
  else next month.
- Dates travel with rows. Rows were taken 2026-08-27/28, re-run 08-30; the 09-02 rows are build
  `b81c99b47`.
- Unmeasured entries show a dash. I would rather have a hole than a guess.

## pp and tg

| Column | What is measured | What it decides |
|---|---|---|
| `pp` | Prompt tokens consumed per second while the cache is built | Time to first token on a long prompt |
| `tg` | Decoded tokens per second, one sequence | Streaming speed once the answer starts |

Both depend on how full the cache is, so every row states a depth. `@9k` is shallow and is the chat
turn number. `@max` walks to roughly 98% of `-c` and is the number for a long agent transcript. On a
static-KV backend they differ by a factor, and quoting the shallow one for a 250k-token job is the
usual way a local benchmark misleads.

`llama-bench` measures the engine, not the serving path. The gateway adds tokenisation, queueing and
a possible cold start, so HTTP throughput is lower and not comparable to a bench row. The cards keep
them apart.

## What this does not claim

- Not portable. One model, one quant, one build, one card.
- Not a leaderboard. Entries differ in quant, context and KV dtype on purpose, and every difference
  is stated so you can match your own constraint.
- Not live. These are snapshots; the engine moves faster than the table.

## Reproducing a row

1. Take the GGUF path and quant from the model page.
2. Take the engine build from the card's `Inference:` line. A different build is a different kernel
   set.
3. Run the same prompt and generation lengths at the same cache depth. `@max` rows need the cache
   filled to the same depth, not merely a long prompt.
4. Compare on [benchmarks](/benchmarks/) and treat anything inside the run-to-run spread as equal.
