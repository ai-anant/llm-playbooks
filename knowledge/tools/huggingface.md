---
title: Hugging Face Hub
slug: huggingface
role: Source · weights
tagline: Where the GGUF files come from, including the community quants most of these entries use.
repo: https://github.com/huggingface/huggingface_hub
docs: https://huggingface.co/docs/huggingface_hub
order: 7
count_label: "source of the weights"
---

## What it is

The Hub is the distribution layer for open weights: model repositories, dataset repositories, and a
CLI (`hf`) plus Python library for fetching them. For this stack the relevant part is the GGUF
ecosystem — authors publish quantised files at several bit-widths, and quantisers such as unsloth and
bartowski publish whole ladders (Q2 through Q8, plus IQ variants) for a single base model.

That matters because the quant is a first-class design decision here. The card records not just "Q4"
but the exact repo and file, so the entry can be reproduced byte-for-byte.

## Where it shows up here

Every entry's `Source:` line points at a Hub repository — the base model for self-quantised entries,
the GGUF repo for downloaded ones. The catalogue links each model page back to it.

## What to know before adopting

- **A GGUF is only as good as its conversion.** Chat templates, tokenizer fixes and imatrix data are
  baked in at conversion time; two "Q4_K_M" files of the same model from different uploaders are not
  the same artefact.
- **Size labels lie on pruned/abliterated models.** Expert-pruned MoE checkpoints keep a base model's
  name while carrying fewer experts — read the config, not the filename.
- **Pin revisions.** `main` moves. A card that reproduces is one where the weight file and the engine
  commit are both pinned.
- **Bandwidth is the real cost.** Fetching a 30 GB quant per rig is a deployment step; mirror or cache
  it locally if you rebuild machines often.
