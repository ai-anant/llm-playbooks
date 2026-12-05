---
title: Ollama
slug: ollama
role: Alternative · engine + runtime
tagline: The shortest path from zero to a local chat model — a llama.cpp runtime with a model registry bolted on.
repo: https://github.com/ollama/ollama
order: 10
---

## What it is

Ollama bundles an inference runtime (llama.cpp under the hood) with a model registry, a Modelfile
format for packaging prompts and parameters, and a daemon that keeps recently used models warm.
`ollama run <model>` pulls and starts it; an OpenAI-compatible endpoint is available for clients.

It is the option to recommend to someone who wants a model answering questions in five minutes and
does not want to think about quantisation or KV cache dtypes.

## Where it shows up here

Not in this fleet. These cards exist because the interesting questions — which quant, what KV dtype,
how much context fits, which flag moved prefill — are exactly the questions Ollama hides behind
defaults. It is listed here because it is a legitimate front door, and because a Modelfile is a fine
way to distribute a prompt stack even if the serving layer is something else.

## What to know before adopting

- **Defaults are opinions.** Context length, quantisation and sampling are chosen for you; the
  environment variables that change them are less discoverable than a llama-server command line.
- **It lags upstream llama.cpp.** Kernel and backend improvements land here after they land there, so
  a card's measured numbers will not reproduce exactly on the same date.
- **One model per port, no gateway.** Running several models means several daemons or a swap layer
  in front — the job llama-swap does here.
- **Great for laptops and demos, thin for tuning.** Once you are chasing prefill at 200k context, you
  will end up passing llama.cpp flags anyway.
