---
title: Playbooks
slug: playbooks
tagline: The conventions these entries follow, and how to add one.
eyebrow: operations
---

These are the choices that survived three rigs. They are not universal rules about local inference.

## Entry shape

An entry is a llama-swap stanza plus a card. The stanza carries what the gateway needs: `name`,
`description`, `cmd`, `ttl`, `checkEndpoint` where the engine's health path is not `/health`, and
`pricing`. The card carries what a human needs: type, parameters, source, quant, KV policy, context,
template, and the measured row.

## Bind to loopback

`--host 127.0.0.1 --port ${PORT}` appears on essentially every llama.cpp entry. The engine never
faces the network, the gateway allocates the port, and several entries coexist without a hand-kept
port map.

## Offload everything

All 66 llama.cpp entries pass `-ngl 999`. Hand-computing layer counts per model loses to the runtime's
partial offload, and guessing shows up as a model running at a third of its speed. When the model
genuinely does not fit, the lever is explicit: `--n-cpu-moe N` keeps N expert layers in host RAM,
which is how a 118B-A8B runs on a 32 GB card. It costs host bandwidth, and the notes say so.

## Context, then KV dtype

Context comes from measured VRAM fit, not from the model's advertised maximum. F16 KV where the
cache fits, q8_0 where it does not; q8_0 is often what makes 200k reachable. At shallow depth the
cost is a rounding error. Past about 100k the cache dtype becomes the decode bottleneck, which is the
measurement that justifies paying it. `--override-kv` is used where a GGUF declares a smaller window
than the runtime can serve.

## Speculation is per model

About a third of the entries pass `--spec-type`, never the same value. `draft-mtp` where the model
ships MTP heads, `ngram-mod` for verbatim-repetitive output, both together for mixed work with
`--spec-draft-n-max 3` to keep wasted drafts small. Without MTP heads or repetition, speculation is
a tax.

## Sampling in the entry

Unattended clients rarely set sampling, so entries set `--top-k`, `--min-p` and `--temp` for a
baseline, and advertise reasoning efforts where the model supports them. Abliterated models need an
explicit `--repeat-penalty` or they loop; that is a model requirement, not taste.

## Adding an entry

1. Bench it. A model without a `pp`/`tg` row is a rumour.
2. Write the stanza in the rig's `models/` directory, shaped like its neighbours.
3. Record every flag with the value used and what it buys. If it exists because of a measurement,
   put the number in the notes.
4. Log incidents with date and build. That is what makes the file a playbook.
5. Add it to the rig roster.
6. `python3 site/build.py`. The build fails on a broken link, an orphan page or a missing anchor.

## Publishing

```bash
python3 tools/refresh_prs.py    # PR state snapshot, needs a token
python3 site/build.py           # generate + audit site/public/
tools/publish.sh                # push to gh-pages
```

`site/public/` is disposable. Every model page is rebuilt from `cards/`, so a fact changes in the
card or in `knowledge/`, never in the output.
