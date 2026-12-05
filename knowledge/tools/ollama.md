---
title: Ollama
slug: ollama
role: Alternative · runtime
tagline: The shortest path from zero to a local chat model.
repo: https://github.com/ollama/ollama
order: 10
---

## What it is

A llama.cpp runtime with a model registry and a Modelfile format on top. `ollama run` pulls and
starts a model; an OpenAI-compatible endpoint is available for clients.

## Why it is not in my stack

It hides exactly what I am measuring: which quant, which KV dtype, how much context fits, which flag
moved prefill. It is still the right first step for someone who wants a model answering in five
minutes, and a Modelfile is a decent way to ship a prompt stack.

## Traps

- Defaults are opinions. Context, quant and sampling are chosen for you and are less discoverable
  than a llama-server command line.
- It lags upstream llama.cpp, so a card's numbers will not reproduce exactly on the same date.
- One model per port. Several models means several daemons or a swap layer in front.
