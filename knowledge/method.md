---
title: Method
slug: method
tagline: Where every number on this site came from, what it measures, and what it deliberately does not claim.
eyebrow: method
---

A card is only useful if you can trust its numbers and reproduce its config. That rules out most of
what gets published about local inference: vendor tok/s slides, single-run laptop benchmarks, and
"it feels fast" notes. What follows is the discipline behind these entries.

[TOC]

## Provenance

- **Configs are the deployed files.** Each `cards/*/models/*.md` stanza is copied from the live
  llama-swap YAML, then checked against the running server. Host names and local usernames are the
  only edits: they become neutral markers (`the Arc B70 box`, `the RTX PRO 5000 box`, the `M4 Max
  laptop`, `~/`).
- **Weights and engines are pinned.** An entry records the GGUF path and, where relevant, the engine
  build and commit (`fleet-stable-20261021 @ 458f4d672`). A measurement without a pinned build is a
  measurement of something else next month.
- **Dates travel with rows.** The August rows were taken on 2026-08-27/28, re-run on 08-30, and the
  rows labelled 09-02 were measured on that date against build `b81c99b47`. Where a card mixes
  dates, it says so.
- **Absence is recorded.** An entry with no bench row is not "fast" or "slow" — it is unmeasured, and
  the site renders it as a dash rather than a guess.

## What `pp` and `tg` mean

| Column | What is being measured | What it decides |
|---|---|---|
| `pp` | Prompt processing: tokens of the prompt consumed per second while the KV cache is built | Time to first token on a long prompt; how long a document takes to become answerable |
| `tg` | Token generation: decoded tokens per second, one sequence | Streaming speed once the answer starts |

Both depend on how full the cache already is, which is why every row states a depth:

- **`@9k`** — shallow. This is the chat-turn number.
- **`@max`** — a walk to roughly 98% of the configured `-c`. This is the honest number for a long
  agent transcript, and on a static-KV backend it is typically far lower than `@9k`.

Mixing the two is the most common way a local-inference benchmark misleads: quoting a shallow decode
number for a 250k-token retrieval workload overstates it by a factor.

## llama-bench is not the serving path

`llama-bench` measures the engine directly. The gateway adds tokenisation, queueing, detokenisation
and a cold start if the model was swapped out. That makes HTTP-measured throughput lower, and it makes
the two numbers non-comparable — not wrong, just different axes. Cards keep bench rows; the
`Measured:` summary lines record serving-path observations separately, and the two are never mixed in
one table.

Two engine-specific caveats are worth carrying:

- **MoE prefill.** llama-bench's synthetic prompt does not reproduce the expert locality of a real
  conversation, so serving-path `pp` on MoE models is often better than the bench row — the arc card
  measures roughly 40% better.
- **Thermals.** On a laptop, a single run is a best case. Repeat, compare the spread, keep the median.

## What this site does not claim

- **Not portable.** A number belongs to one model, one quant, one engine build and one card. It is not
  a statement about the model class, the vendor, or "NVIDIA vs Intel".
- **Not a leaderboard.** Entries differ in quant, context and KV dtype by design; the point is that
  every difference is stated so you can pick the one that matches your constraint.
- **Not live.** Benchmarks are snapshots. The engine moves fast enough that a six-week-old row is a
  historical record rather than today's performance.

## Reproducing a row

1. Take the entry's GGUF path and quant from its model page.
2. Take the engine build from the card's `Inference:` line; a different build is a different kernel
   set.
3. Run the same prompt and generation lengths and the same KV-cache depth as the row you are checking.
   The `@max` rows need the cache walked to the same fill level, not just a long prompt.
4. Compare with the table on [benchmarks](/benchmarks/), and treat anything within the run-to-run
   spread as equal.
