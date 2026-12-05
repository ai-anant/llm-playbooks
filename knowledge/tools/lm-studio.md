---
title: LM Studio
slug: lm-studio
role: Alternative · desktop
tagline: A desktop app with a model browser and a local API behind it.
repo: https://lmstudio.ai
order: 11
---

## What it is

A GUI for running local models on macOS, Windows and Linux. It searches and downloads GGUF, and MLX
on Apple silicon, manages quantisation choices, runs a local OpenAI-compatible server, and exposes
context length, offload and KV quantisation.

## Why it is not in my stack

Serving here is headless and gateway-managed, which is the opposite of a desktop app. I do hand it to
people who want to test a card's model on their own laptop before copying the entry: same weights,
same quant family, far less setup.

## Traps

- The bundled runtime is not upstream HEAD. Version skew is the usual reason a card does not
  reproduce in the app.
- Not a server: no swap groups, no TTL across many models, no accounting.
- The GGUF it downloads is the same artefact the entries point at, so a test here does transfer.
