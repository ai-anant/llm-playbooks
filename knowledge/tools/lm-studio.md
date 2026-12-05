---
title: LM Studio
slug: lm-studio
role: Alternative · desktop runtime
tagline: A desktop app that hides a llama.cpp (or MLX) runtime behind a model browser and a local API.
repo: https://lmstudio.ai
order: 11
---

## What it is

LM Studio is a GUI for running local models on macOS, Windows and Linux. It searches and downloads
GGUF (and MLX on Apple silicon), manages quantisation choices, runs a local server with an
OpenAI-compatible endpoint, and exposes enough runtime knobs — context length, GPU offload, KV cache
quantisation — to matter.

Its practical role is the same as a card in this repository: it tells you whether a model fits on your
machine and how fast it feels, before you commit to a serving stack.

## Where it shows up here

Not in this fleet. Serving here is headless and gateway-managed, which is the opposite of a desktop
app's design. But it is the tool to hand someone who wants to test a card's model on their own laptop
before copying the entry: same weights, same quant family, a fraction of the setup.

## What to know before adopting

- **The bundled runtime is not upstream HEAD.** Version skew against llama.cpp is the usual reason a
  number from a card does not reproduce in the app.
- **Not a server.** No swap groups, no TTL management across many models, no multi-user accounting —
  fine for one person, awkward for a fleet.
- **Quantisation choices map to files you can reuse.** The GGUF it downloads is the same artefact the
  entries point at, so a test here does transfer.
