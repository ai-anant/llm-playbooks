---
title: Hugging Face Hub
slug: huggingface
role: Source · weights
tagline: Where the GGUF files come from, including community quants.
repo: https://github.com/huggingface/huggingface_hub
docs: https://huggingface.co/docs/huggingface_hub
order: 7
count_label: source of the weights
---

## What it is

The distribution layer for open weights: model and dataset repositories, plus the `hf` CLI and
Python library to fetch them. For this stack the useful part is the GGUF ecosystem, where a base
model gets published as a ladder of quants from Q2 to Q8.

## Why it is here

Every entry's `Source:` line points at a Hub repository, the base model for self-quantised entries
and the GGUF repo for downloaded ones. Pinning the repo and the file is how an entry stays
reproducible.

## Traps

- A GGUF is only as good as its conversion. Chat template, tokenizer fixes and imatrix data are baked
  in at conversion time, so two Q4_K_M files of one model are not the same artefact.
- Size labels lie on pruned and abliterated models. Read the config, not the filename.
- `main` moves. Pin the revision or the card stops reproducing.
- Fetching 30 GB per machine is a deployment step. Cache it locally.
