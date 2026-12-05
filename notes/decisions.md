# Decision log

Status per entry: **settled** (do not relitigate without new information), **provisional** (revisit if
it hurts), **open** (needs a decision).

## Site generator: hand-rolled Python, not Hugo — settled

`site/build.py` reads `cards/` directly and renders HTML. Why: the content is 81 near-identical
records plus a dozen prose pages; a generator that parses the source of truth means a card edit cannot
leave a stale page behind, and the audit gates run inside the same process that writes the files.

Cost: templates are Python f-strings, so a designer editing markup edits Python. Accepted because the
page shapes are few and stable, and because Hugo's data pipeline would still need this parser.

## Deploy: `gh-pages` branch, not an Actions workflow — settled

The publishing token has `repo` but not `workflow`, and a workflow file cannot be committed with it.
Branch publishing works today, keeps the build offline-reproducible and does not put generated HTML in
`main`'s history. `tools/publish.sh` is the entire deploy.

If Actions is ever wanted: move `ci/pages.yml`-style workflow into `.github/workflows/` from the
GitHub UI (or a token with `workflow`), then `PUT /repos/{owner}/{repo}/pages {"build_type":"workflow"}`
— switching an already-enabled branch site silently fails otherwise.

## Canonical URL: `https://ai-anant.github.io/llm-playbooks/` — provisional

The fork publishes here. If a custom domain or the upstream repository publishes instead, set
`SITE_URL` / `SITE_BASE` at build time; no template changes are needed. `REPO_URL` and
`UPSTREAM_URL` are environment variables for the same reason.

## Data model: one page per deployed entry, not per model — settled

The same weights appear three or four times across rigs and quants, and the differences *are* the
content. Grouping by model name would hide the comparison that makes the catalogue useful. Tags
carry the cross-cutting properties; the entry page carries the specifics.

## Tags derived, never hand-applied — settled

Vision, MTP, MoE, reasoning, uncensored, image generation, speculative decoding are computed from the
entry's own fields and flags (`--mmproj` implies vision, `spec-type` containing `mtp` implies MTP, and
so on). Hand-tagging 81 records drifts immediately; derived tags cannot.

Weak spot: `thinking` matches on the word "reasoning" in a model's type, so a model that merely
supports reasoning looks tagged. Accepted until a card records it explicitly.

## Upstream PR state: API snapshot, not the cards — settled

Cards were written when the PR was opened; several have merged since. `tools/refresh_prs.py` writes
`site/data/prs.json`, and the site reports state, merge date and diff size from it. Impact text still
comes from the card that measured it, because the API has no idea what the change bought.

## Copy voice: field notes, not marketing — settled

Site copy follows `knowledge/` plus the build gate: first person, British spelling, no em dashes, no
manufactured contrasts (`build.py` fails on a banned phrase list, on an em dash in authored copy, and
on a page exceeding its prose word budget). The first draft of this site broke that rule and read like
a product page; the gate exists so the next edit cannot drift back.

## Benchmarks: dash, never interpolate — settled

28 of 81 entries have llama-bench rows. The other 53 render as "—" with a note that the entry was
never benched. Estimates or "should be about" values would poison the tables.

## Open questions

- **Model family pages.** A per-family page (all Qwen3.8 27B variants across rigs/quants) would make
  cross-quant comparison easier than filtering. Not built; needs a reliable family key, and slugs are
  not one.
- **Live numbers.** Nothing on the site is measured at build time; everything is a snapshot from the
  cards. Wiring a `llama-bench` cron would make the tables current but would also make the site depend
  on a live rig.
- **Search.** Client-side filtering is a substring match over name/quant/type. Good enough at 81
  entries; would need an index at a few hundred.
