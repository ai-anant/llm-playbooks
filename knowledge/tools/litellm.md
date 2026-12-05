---
title: LiteLLM
slug: litellm
role: Client · proxy
tagline: One OpenAI-shaped API over many providers, with keys, budgets and fallbacks in front of them.
repo: https://github.com/BerriAI/litellm
docs: https://docs.litellm.ai
order: 9
---

## What it is

LiteLLM is a Python library and proxy that normalises provider APIs to the OpenAI schema. The proxy
mode adds what a shared deployment needs: virtual keys per user, spend tracking, rate limits, retries
and fallbacks across model backends.

The pairing that matters here is LiteLLM in front of llama-swap. llama-swap solves "many local models,
one port, on demand"; LiteLLM solves "who is allowed to call which of them, and what did it cost".
The gateway entries in this fleet already carry per-entry `pricing`, which is the metadata that makes
the second job possible.

## Where it shows up here

Not in this fleet — the rigs are single-operator and the gateway stats page is enough. The pricing
fields on the entries exist so that adding a proxy later is a configuration change rather than a
re-instrumentation.

## What to know before adopting

- **It adds a hop and a potential bottleneck.** Streaming through a Python proxy is fine for a handful
  of users and noticeable at scale; test with your own concurrency.
- **Model names become routing keys.** Decide the naming scheme once: `rig/model` is easier to reason
  about than an opaque alias that hides which machine answered.
- **Budgets are estimates.** Token accounting differs per provider (and per tokenizer); treat the
  numbers as guard-rails, not invoices.
- **Health checks multiply.** Three layers (proxy → swap → engine) means three places a cold start can
  time out; set the outer timeouts longer than the inner ones.
