---
title: LiteLLM
slug: litellm
role: Client · proxy
tagline: One OpenAI-shaped API over many providers, with keys and budgets.
repo: https://github.com/BerriAI/litellm
docs: https://docs.litellm.ai
order: 9
---

## What it is

A Python library and proxy that normalises provider APIs to the OpenAI schema. Proxy mode adds
virtual keys, spend tracking, rate limits, retries and fallbacks across backends.

## Why it is not in my stack

These rigs are single-operator and the gateway stats page is enough. The pairing is obvious though:
llama-swap solves many local models behind one port on demand, LiteLLM solves who may call which of
them and what it cost. That is why every entry carries `pricing`, so adding a proxy later is a config
change rather than re-instrumentation.

## Traps

- It adds a hop. Streaming through a Python proxy is fine for a few users and noticeable at scale.
- Model names become routing keys. Decide the scheme once, `rig/model` beats an opaque alias.
- Budgets are estimates. Token accounting differs per tokenizer; treat them as guard-rails.
- Three layers means three timeouts. Outer ones must be longer than inner ones.
