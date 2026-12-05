# Brief

As given (2026-12-05):

> Restructure the repository. Use this base and add a proper GitHub Pages website around it. The
> website should give people ideas about all things LLM. For example I use llama-swap or llama.cpp and
> other tools — we list those. We list models, we segregate models via tags and properties so people
> can identify the models they need. We show llama.cpp options, we show values like tg, pp. We show
> improvements done by anantshri on llama.cpp or llama-swap, and more.

## What that turns into

1. **A catalogue, not a dump.** Every deployed entry parsed into structured data, filterable on
   properties it actually has (rig, engine, capability, quant family, scale, context class).
2. **Numbers with a method.** `tg` and `pp` at two depths each, on the card they were measured on,
   with a page explaining what the numbers mean and what they do not claim.
3. **A flag reference built from real usage.** Every flag these servers pass, how many entries pass
   it, the values used and the description recorded next to it.
4. **Tools, not just engines.** llama.cpp and llama-swap in the fleet; vLLM, MLX, sd-server,
   llama-bench, HF Hub, Open WebUI, LiteLLM, Ollama, LM Studio as the surrounding pieces — each page
   says whether it is in this fleet or an alternative.
5. **Upstream work as evidence.** The PRs to llama.cpp and llama-swap, with the measured impact that
   motivated each one, verified against the GitHub API rather than a hand-maintained table.

## Non-negotiables

- Nothing invented. A missing bench row renders as a dash, not an estimate.
- No cross-rig comparisons presented as facts about a model.
- The repo stays the source of truth; the site is generated from it and fails the build on broken
  links, orphan pages, duplicate titles or dead anchors.
