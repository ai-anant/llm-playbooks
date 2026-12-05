# llm-playbooks

Public inference-server configuration details: deployed llama-swap configs, one file per model, per
rig, plus OS-level customizations, a flag reference and a measurement method that says where every
number came from.

**The site is the readable version of this repository:**
https://ai-anant.github.io/llm-playbooks/: catalogue, benchmarks, flag reference, upstream work.

## Structure

| Path | What lives there |
|---|---|
| `cards/` | One folder per GPU/config type. Each has `README.md` (card, stack, roster, macros, upstream PRs), `models/` (one file per deployed entry) and `customization/` (one file per OS/hardware-level change). **This is the source of truth.** |
| `knowledge/` | Prose that both GitHub and the site render: `tools/` (one page per engine, gateway, client), `method.md` (how numbers were taken), `playbooks.md` (the conventions entries follow). |
| `site/` | The static-site generator: `build.py` parses `cards/` into data, renders pages into `site/public/`, then audits the result. Templates in `site/templates/`, CSS/JS in `site/static/`. |
| `tools/` | `refresh_prs.py` (snapshot upstream PR state from the GitHub API), `publish.sh` (build + push to `gh-pages`). |
| `notes/` | The brief, the decision log and the deploy runbook. It records why the site is shaped this way. |

## Model file anatomy

Every file in `cards/*/models/` has the same sections:

1. **llama-swap entry** — the gateway fields set for that entry (ttl, health check, group, capabilities, pricing).
2. **Config block** — the verbatim YAML stanza as deployed.
3. **cmd parameters** — every flag in this entry's engine invocation, with the actual deployed value and what it does (KV policy, spec-decode settings, CPU-offload levers, sampling defaults).
4. **env parameters** — per-entry environment variables (GPU pinning, venv overrides).
5. **Gateway parameter reference** — the common gateway fields (identical meaning across all models; kept short).
6. **Measured / Notes** — benchmark rows with dates, incidents, and llama.cpp PRs authored from this deployment (`author:anantshri`).

## Building the site

```bash
python3 -m pip install markdown pyyaml     # only dependencies
python3 site/build.py                      # -> site/public/, fails on broken links, orphan pages,
                                           #    duplicate titles, missing anchors
python3 -m http.server -d site/public 8080 # preview at http://localhost:8080/llm-playbooks/
```

`site/public/` is generated and never edited by hand. Model, rig, benchmark, flag and upstream pages
are all derived from `cards/` and `site/data/prs.json` at build time, so a card edit cannot leave the
site stale.

To preview at the server root, build with `SITE_BASE=/ SITE_URL=http://localhost:8080/`.

## Publishing

```bash
python3 tools/refresh_prs.py   # optional: refresh the upstream PR snapshot (needs a token)
tools/publish.sh               # build, then force-push site/public/ to the gh-pages branch
```

GitHub Pages serves the `gh-pages` branch of this fork. There is no Actions workflow: publishing from
a branch avoids needing a token with `workflow` scope, and keeps the build reproducible offline.

## Sources and provenance

- Config blocks are the deployed files, checked against the running servers; only host names and local usernames are rewritten to neutral markers (`the Arc B70 box`, `the RTX PRO 5000 box`, `the M4 Max laptop`, `the L40S box`, `~/`).
- Measured numbers are `llama-bench` rows taken 2026-08-27/28, re-measured 2026-08-30, with 09-02-dated rows measured 2026-09-02 (build `b81c99b47`). Method notes live in each card README and in [`knowledge/method.md`](knowledge/method.md).
- `tg@9k` rows are shallow decode; `tg@max` is a walk to ~98% of the configured context and is the only deep-decode number. Do not mix these with HTTP-gateway measurements.
- Numbers were measured on the specific hardware described. They are not portable claims about the model or the card class.

## Upstream llama.cpp / llama-swap PRs from these deployments

All authored by `anantshri` against Intel Arc Pro B70 (SYCL) unless noted. State is a snapshot from
the GitHub API (`tools/refresh_prs.py`), not a hand-maintained list.

| PR | State | What it fixed / gained |
|---|---|---|
| [#28918](https://github.com/ggml-org/llama.cpp/pull/28918) | merged 2026-09-21 | Coalesce MKL-FA softmax loads: softmax kernel 2407->440 ms (5.5x); pp@126k +49% |
| [#28931](https://github.com/ggml-org/llama.cpp/pull/28931) | merged 2026-09-23 | MMVQ GLU fusion for mixed quants + rms_norm+scale + ssm_conv+silu fusions; tg +1.5-1.8% |
| [#29107](https://github.com/ggml-org/llama.cpp/pull/29107) | merged 2026-10-14 | IQ3 persistent reorder: IQ3 tg256@9k 12.30->21.59 tok/s |
| [#29171](https://github.com/ggml-org/llama.cpp/pull/29171) | merged 2026-10-07 | GLM-4.7 Flash MLA prefill via MKL-FA: pp@8192 3.01x, pp@64000 5.64x |
| [#30604](https://github.com/ggml-org/llama.cpp/pull/30604) | merged 2026-10-21 | IQ3 crash fix after the reorder (NaN/garbage with MTP) |
| [#30606](https://github.com/ggml-org/llama.cpp/pull/30606) | merged 2026-11-26 | BMG D=256 single-query decode -> FA vector kernel (Spark 4B class) |
| [#30976](https://github.com/ggml-org/llama.cpp/pull/30976) | merged 2026-10-29 | Vectorized reordered dequant stores: Q4_K +14.7-18.7%, Q6_K +28.7%, IQ3_S +21.1%, MXFP4-MoE +57-62% |
| [#32486](https://github.com/ggml-org/llama.cpp/pull/32486) | open | F16-KV + re-tiled Q8_0 dpas decode arms: served MTP TG @~125k +37-39% |
| [#30728](https://github.com/ggml-org/llama.cpp/pull/30728) | open | Metal GQA fa_vec decode (Apple M4 Max card) |
| [#1158](https://github.com/mostlygeek/llama-swap/pull/1158) | merged 2026-09-27 | Hardware detection for the gateway |
| [#1159](https://github.com/mostlygeek/llama-swap/pull/1159) | open | sysfs GPU stats provider |
| [#1082](https://github.com/mostlygeek/llama-swap/pull/1082) | closed (unmerged) | Hwdetect fix |

## License

Content is CC0-1.0 (see `LICENSE`).
