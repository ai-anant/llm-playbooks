---
title: Playbooks
slug: playbooks
tagline: The conventions behind these entries — how an entry is shaped, which flags are non-negotiable, and how to add one.
eyebrow: operations
---

These are the rules the catalogue follows. They are not universal truths about local inference; they
are the choices that survived running three rigs for months, stated so the next entry looks like the
last one.

[TOC]

## Every entry follows the same shape

An entry is one llama-swap stanza plus a card. The stanza carries only what the gateway needs:

- `name` / `description` — the display name and the structured one-liner the UI shows.
- `cmd` — the engine invocation, one flag per line, no shell tricks.
- `ttl` — how long the backend survives idle.
- `checkEndpoint` — non-default only for engines whose health path is not `/health`.
- `pricing` — per-1M-token estimates, so a proxy can do accounting later.

The card adds what the gateway does not need but a human does: type, parameters, source, quant, KV
policy, context, chat template, and the measured row.

## Bind to loopback and let the gateway own the port

`--host 127.0.0.1 --port ${PORT}` appears on essentially every llama.cpp entry here. The engine is
never reachable from the network; llama-swap allocates the port and is the only listener. This is also
what makes several entries able to coexist on one machine without a port map maintained by hand.

## Offload everything, then fight about the rest

All 66 llama.cpp entries pass `-ngl 999`. Hand-computing layer counts per model is a losing game:
the runtime handles partial offload better than a number in a config file, and the failure mode of
guessing is a model that silently runs at a third of its speed.

When the model genuinely does not fit, the lever is explicit: `--n-cpu-moe N` keeps N expert layers
in host RAM, which is how a 118B-A8B and a 35B-A3B run on a 32 GB card. It costs host bandwidth, and
the cards say so in the notes rather than pretending the spill is free.

## Size the context by measured fit, then pick the KV dtype

Context is chosen from VRAM arithmetic confirmed by a bench row, not from the model's advertised
maximum. Two policies coexist in this fleet:

- **F16 KV** where the cache fits — cheapest for decode quality.
- **q8_0 KV** where it does not, often to reach 200k+ context. At shallow depth the cost is a rounding
  error; past ~100k tokens the cache dtype itself becomes the decode bottleneck, which is exactly the
  measurement that justifies paying it.

`--override-kv` is used where a GGUF declares a smaller window than the runtime can serve, so the
number in the card is the number the engine actually allocated.

## Speculative decoding is per-model, not global

About a third of the entries pass `--spec-type`, and never the same value:

- `draft-mtp` where the model ships MTP heads — cheap speculation with no second model to load.
- `ngram-mod` for output that is verbatim-repetitive (code edits, long quotes).
- Both together where the workload is mixed, with `--spec-draft-n-max 3` keeping wasted drafts small.

If the model has no MTP heads and the workload is not repetitive, speculation is a tax: measure before
keeping it.

## Sampling defaults belong in the entry

Unattended clients rarely set sampling. So the entry sets `--top-k` / `--min-p` / `--temp` for a sane
baseline, and the gateway advertises reasoning efforts where the model supports them. Abliterated
models are the exception that proves the rule: they loop without an explicit `--repeat-penalty`, and
the card records that as a model-card requirement rather than a taste preference.

## Adding an entry

1. **Bench first.** A model without a `pp`/`tg` row is a rumour. Take the shallow and deep rows on the
   card it will run on.
2. **Write the stanza** in the rig's `models/` directory, one file per entry, shaped like its
   neighbours.
3. **Record the flags** — every flag the invocation passes, with the value used and one line on what
   it buys. If a flag is there because of a measurement, put the number in the notes.
4. **Note the incidents.** Anything that crashed, looped, or was slower than expected belongs in
   `Notes`, with the date and the build. That is what turns a config dump into a playbook.
5. **Add it to the rig roster** so the README and the site agree.
6. **Rebuild the site**: `python3 site/build.py`. The build fails on a broken link, a duplicate title,
   an orphan page or a missing anchor, so a typo in a cross-reference cannot ship.

## Publishing

```bash
python3 tools/refresh_prs.py     # snapshot upstream PR state (needs a token)
python3 site/build.py            # generate + audit site/public/
tools/publish.sh                 # push site/public/ to the gh-pages branch
```

The site is generated, never hand-edited: `site/public/` is disposable, and every model page is
rebuilt from `cards/` on each run. If a fact changes, it changes in the card or in
`knowledge/*.md`, then the site is regenerated.
