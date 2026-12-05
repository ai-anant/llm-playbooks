#!/usr/bin/env python3
"""Build the static site into site/public/.

    python3 site/build.py            # build + audit
    SITE_BASE=/ SITE_URL=http://localhost:8000/ python3 site/build.py

Everything on the model, rig, benchmark, flag and upstream pages is derived
from cards/ and site/data/prs.json. Prose pages come from knowledge/*.md.
"""
from __future__ import annotations

import collections
import hashlib
import html
import json
import os
import posixpath
import re
import shutil
import sys
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
OUT = SITE / "public"
TPL = SITE / "templates"

sys.path.insert(0, str(SITE / "lib"))
import cards  # noqa: E402

BASE = os.environ.get("SITE_BASE", "/llm-playbooks/")
SITE_URL = os.environ.get("SITE_URL", "https://ai-anant.github.io/llm-playbooks/").rstrip("/") + "/"
REPO_URL = os.environ.get("REPO_URL", "https://github.com/ai-anant/llm-playbooks")
UPSTREAM_URL = os.environ.get("UPSTREAM_URL", "https://github.com/anantshri/llm-playbooks")
BLOB = REPO_URL + "/blob/main"
RAW = REPO_URL + "/raw/main"
BRANCH = "main"

NAV = [
    ("/models/", "Models"),
    ("/rigs/", "Rigs"),
    ("/benchmarks/", "Benchmarks"),
    ("/flags/", "Flags"),
    ("/tools/", "Tools"),
    ("/improvements/", "Upstream"),
    ("/method/", "Method"),
]

RIG_SHORT = {
    "intel-arc-pro-b70-sycl": "Arc B70",
    "nvidia-rtx-pro-5000-48gb-cuda": "RTX PRO 5000",
    "apple-m4-max-128gb-unified": "M4 Max",
}

ENGINE_LABEL = {
    "llamacpp": "llama.cpp",
    "vllm": "vLLM",
    "mlx": "MLX",
    "applefm": "Apple FM",
    "other": "other",
}

TAG_LABEL = {
    "vision": "Vision",
    "mtp": "MTP",
    "moe": "MoE",
    "thinking": "Reasoning",
    "uncensored": "Uncensored",
    "image": "Image",
    "spec-decode": "Spec decode",
}

FLAG_GROUPS = [
    ("Request & bind", ["--host", "--port", "--alias", "-np", "--served-model-name",
                         "--served-name", "--name", "--listen-ip", "--listen-port"]),
    ("Weights & loading", ["-m", "--model", "--mmproj", "-md", "--llm", "--llm_vision",
                           "--clip_l", "--t5xxl", "--diffusion-model", "--vae", "--device",
                           "--workflow", "--output-dir", "--quantization", "--override-kv",
                           "--language-model-only", "--backend", "--context", "--no-drafts",
                           "--no-update-check"]),
    ("Compute & offload", ["-ngl", "-b", "-ub", "--n-cpu-moe", "-lm", "-lzm", "--flash-attn"]),
    ("Context & KV cache", ["-c", "--cache-type-k", "--cache-type-v", "--max-model-len",
                            "--kv-cache-dtype", "--no-enable-prefix-caching",
                            "--gpu-memory-utilization", "--max-num-seqs"]),
    ("Chat, tools & reasoning", ["--jinja", "--chat-template-kwargs", "--chat-template-file",
                                 "--reasoning-format", "--reasoning", "--reasoning-effort",
                                 "--reasoning-budget", "--reasoning-parser",
                                 "--enable-auto-tool-choice", "--tool-call-parser"]),
    ("Speculative decoding", ["--spec-type", "--spec-draft-n-max", "--spec-draft-p-min",
                              "--speculative-config"]),
    ("Sampling defaults", ["--top-k", "--top-p", "--min-p", "--temp", "--repeat-penalty",
                           "--repeat-last-n"]),
    ("Vision", ["--image-min-tokens"]),
    ("Diffusion", ["--cfg-scale", "--sampling-method"]),
]

# repo path -> site URL, filled in before rendering so relative .md links between
# pages of this site resolve to pages, not to GitHub blob URLs.
PAGE_MAP: dict[str, str] = {}
DOCS: dict[str, dict] = {}


# ----------------------------------------------------------------- helpers

def u(path: str) -> str:
    path = path.lstrip("/")
    return BASE + path


def canonical(rel: str) -> str:
    return SITE_URL + rel.lstrip("/")


def esc(s) -> str:
    return html.escape("" if s is None else str(s), quote=True)


def num(v, digits: int = 0) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and digits == 0:
        return f"{v:,.0f}"
    return f"{v:,.{digits}f}"


def pill(label: str, cls: str = "") -> str:
    return f'<span class="pill {cls}">{esc(label)}</span>'


def tag_pills(tags) -> str:
    out = []
    for t in tags:
        if t in TAG_LABEL:
            out.append(pill(TAG_LABEL[t], t))
    return "".join(out)


def engine_label(e) -> str:
    return ENGINE_LABEL.get(e["engine_family"], e["engine"])


def model_url(e) -> str:
    return u(f"/models/{e['rig']}/{e['slug']}/")


def rig_url(slug: str) -> str:
    return u(f"/rigs/{slug}/")


def tool_url(slug: str) -> str:
    return u(f"/tools/{slug}/")


def short_rig(e) -> str:
    return RIG_SHORT.get(e["rig"], e["rig_name"])


def bench_of(e, key: str):
    return e["bench"].get(key)


# ------------------------------------------------------- markdown rendering

MD = markdown.Markdown(extensions=["extra", "toc", "sane_lists"],
                       extension_configs={"toc": {"toc_depth": "2-2", "permalink": False}})


def read_doc(path: Path):
    text = path.read_text(encoding="utf-8")
    fm = {}
    if text.startswith("---"):
        m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
        if m:
            fm = yaml.safe_load(m.group(1)) or {}
            text = m.group(2)
    return fm, text


def rewrite_links(html_text: str, src_repo_path: str) -> str:
    def repl(m):
        attr, href = m.group(1), m.group(2)
        if re.match(r"^(?:[a-z][a-z0-9+.-]*:|#)", href, re.I):
            return m.group(0)
        if href.startswith("/"):
            # site-absolute link written in a doc: add the deploy subpath
            p, _, f = href.partition("#")
            tail = ("#" + f) if f else ""
            return f'{attr}="{BASE}{p.lstrip("/")}{tail}"'
        path, _, frag = href.partition("#")
        if not path:
            return m.group(0)
        target = posixpath.normpath(posixpath.join(posixpath.dirname(src_repo_path), path))
        suffix = ("#" + frag) if frag else ""
        if target in PAGE_MAP:
            return f'{attr}="{PAGE_MAP[target]}{suffix}"'
        if target.endswith(".md"):
            return f'{attr}="{BLOB}/{target}{suffix}"'
        return f'{attr}="{RAW}/{target}{suffix}"'

    return re.sub(r'(href|src)="([^"]+)"', repl, html_text)


def render_md(text: str, src_repo_path: str) -> str:
    MD.reset()
    return rewrite_links(MD.convert(text), src_repo_path)


# ---------------------------------------------------------------- chrome

def build_nav(current: str) -> str:
    out = []
    for href, label in NAV:
        cur = ' aria-current="page"' if current and href == current else ""
        out.append(f'<a href="{u(href)}"{cur}>{esc(label)}</a>')
    return "".join(out)


def page(rel_path: str, title: str, desc: str, content: str, nav_key: str | None = None,
         head: str = "") -> dict:
    """Render one page into site/public/<rel_path> (file or dir/index.html)."""
    out_path = OUT / rel_path
    if rel_path.endswith("/"):
        out_path = out_path / "index.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tpl = (TPL / "base.html").read_text(encoding="utf-8")
    # canonical form: directory URLs keep their trailing slash, files keep their name
    url_path = rel_path[:-len("index.html")] if rel_path.endswith("index.html") else rel_path
    canon = canonical(url_path)
    html_out = (tpl
                .replace("{{title}}", esc(title))
                .replace("{{desc}}", esc(desc))
                .replace("{{canonical}}", esc(canon))
                .replace("{{css}}", ASSETS["css"])
                .replace("{{js}}", ASSETS["js"])
                .replace("{{nav}}", build_nav(nav_key))
                .replace("{{home}}", u("/"))
                .replace("{{repo_url}}", REPO_URL)
                .replace("{{upstream_url}}", UPSTREAM_URL)
                .replace("{{url_method}}", u("/method/"))
                .replace("{{content}}", content)
                .replace("{{head}}", head))
    leftovers = re.findall(r"\{\{[a-z_]+\}\}", html_out)
    if leftovers:
        raise SystemExit(f"unfilled template placeholders on {rel_path}: {set(leftovers)}")
    out_path.write_text(html_out, encoding="utf-8")
    return {"path": rel_path, "url_path": url_path, "out": out_path, "title": title,
            "desc": desc, "html": html_out, "canonical": canon}


def fingerprint(name: str, data: bytes, ext: str) -> str:
    h = hashlib.sha256(data).hexdigest()[:10]
    fname = f"{name}.{h}.{ext}"
    (OUT / "assets" / fname).parent.mkdir(parents=True, exist_ok=True)
    (OUT / "assets" / fname).write_bytes(data)
    return u(f"/assets/{fname}")


# ------------------------------------------------------------------ data

DATA = cards.load(ROOT)
ENTRIES = DATA["entries"]
RIGS = DATA["rigs"]
BY_RIG = {r["slug"]: [] for r in RIGS}
for _e in ENTRIES:
    BY_RIG[_e["rig"]].append(_e)

PRS = json.loads((SITE / "data" / "prs.json").read_text())
PR_BY_NUM = {(p["repo"], p["number"]): p for p in PRS}

# impact text: prefer the card note (it carries measured deltas), else the README table
IMPACT: dict[tuple[str, int], str] = {}
for _p in PRS:
    IMPACT[(_p["repo"], _p["number"])] = ""


def _clean_impact(text: str) -> str:
    text = re.sub(r"^[\s\-–]*", "", text).strip()
    return text.rstrip(".")


for _r in RIGS:
    for _pr in _r["prs"]:
        key = (_pr["repo"], _pr["number"])
        if not IMPACT.get(key):
            IMPACT[key] = _clean_impact(_pr["summary"])

_readme_prs = cards._rig_prs((ROOT / "README.md").read_text(encoding="utf-8"))
for _pr in _readme_prs:
    key = (_pr["repo"], _pr["number"])
    if not IMPACT.get(key):
        IMPACT[key] = _clean_impact(_pr["summary"])

MERGED = [p for p in PRS if p["merged"]]
OPEN_PRS = [p for p in PRS if not p["merged"]]

# flag index
FLAG_USE: dict[str, dict] = {}
for _e in ENTRIES:
    for _c in _e["cmd"]:
        d = FLAG_USE.setdefault(_c["flag"], {"count": 0, "values": collections.Counter(),
                                            "desc": collections.Counter(), "entries": []})
        d["count"] += 1
        d["values"][_c["value"].strip() or "(flag)"] += 1
        if _c["desc"]:
            d["desc"][_c["desc"]] += 1
        d["entries"].append(_e)

ENTRIES_WITH_FLAGS = sum(1 for e in ENTRIES if e["cmd"])
MEASURED = [e for e in ENTRIES if e["bench"]]


def flag_group(flag: str) -> str:
    for name, flags in FLAG_GROUPS:
        if flag in flags:
            return name
    return "Engine-specific"


# =============================================================== builders

def build_home() -> dict:
    stats = [
        (len(ENTRIES), "deployed configs"),
        (len(RIGS), "rigs"),
        (len(MEASURED), "with llama-bench rows"),
        (len(PRS), f"upstream PRs ({len(MERGED)} merged)"),
        (len(FLAG_USE), "flags documented"),
    ]
    stat_html = "".join(
        f'<div class="stat"><b>{esc(v if not isinstance(v, int) else format(v, ","))}</b><span>{esc(l)}</span></div>'
        for v, l in stats)

    sections = [
        ("/models/", "Catalogue", "Every deployed entry: model, quant, context, KV policy, "
         "measured tg/pp, and the exact flags it ran with.", f"{len(ENTRIES)} entries"),
        ("/benchmarks/", "Benchmarks", "Prompt-processing and token-generation rows per rig, "
         "side by side, with the caveats that make them comparable.", f"{len(MEASURED)} measured entries"),
        ("/flags/", "Flag reference", "The llama.cpp and vLLM flags these servers actually pass, "
         "with the values used and what each one buys.", f"{len(FLAG_USE)} flags"),
        ("/rigs/", "Hardware", "One page per rig: backend, VRAM, gateway settings, macros, roster.",
         f"{len(RIGS)} rigs"),
        ("/tools/", "Stack", "The engines, gateways and clients around the models — what each is for "
         "and where it appears here.", f"{len(TOOLS)} tools"),
        ("/improvements/", "Upstream work", "Fixes and speedups found while running these deployments, "
         "sent upstream to llama.cpp and llama-swap.", f"{len(PRS)} PRs"),
    ]
    cards_html = "".join(
        f'<a class="card" href="{u(href)}"><span class="kicker">{i:02d} · {esc(c)}</span>'
        f'<h3>{esc(t)}</h3><p>{esc(d)}</p></a>'
        for i, (href, t, d, c) in enumerate(sections, 1))

    pr_html = "".join(
        f'<div class="pr"><div class="pr-top"><span class="repo">{esc(p["repo"])}</span>'
        f'<a class="num" href="{esc(p["url"])}" rel="noopener">#{p["number"]}</a>'
        f'<h3>{esc(p["title"])}</h3>{pill("merged", "ok") if p["merged"] else pill("open", "open")}</div>'
        f'<p class="pr-impact">{esc(IMPACT.get((p["repo"], p["number"]), ""))}</p></div>'
        for p in MERGED[:3])

    content = f"""
<section class="hero">
  <span class="eyebrow">self-hosted inference · measured, not marketed</span>
  <h1>Every config that actually ran, and the numbers it produced.</h1>
  <p class="lede">Three rigs. {len(ENTRIES)} deployed model entries. One file per entry, holding the
  llama-swap stanza, every engine flag, the KV-cache policy and the llama-bench row — so a model
  you can run is a thing you can copy, not a thing you have to rediscover.</p>
  <div class="hero-actions">
    <a class="btn btn-primary" href="{u('/models/')}">Browse the catalogue →</a>
    <a class="btn" href="{u('/benchmarks/')}">Read the benchmarks</a>
    <a class="btn" href="{REPO_URL}" rel="noopener">Source on GitHub ↗</a>
  </div>
</section>

<div class="stats">{stat_html}</div>

<h2>What is in here</h2>
<div class="grid grid-3">{cards_html}</div>

<div class="note">
  <p><strong>Two numbers do most of the work.</strong> <code>pp</code> is prompt processing — how fast
  the server swallows the prompt and builds the KV cache, in tokens/sec; it decides how long a long
  document takes to become answerable. <code>tg</code> is token generation — decode speed, the rate
  the answer streams. Both are reported at a stated context depth, because on a static-KV backend
  neither is constant: <code>tg @9k</code> is a shallow read, <code>tg @max</code> is a walk to the
  end of the configured window.</p>
</div>

<h2>Recent upstream work</h2>
<p>Every entry here is a deployment, and deployments find bugs. These came back from the rigs and were
sent upstream — measurements are from the card that produced them.</p>
{pr_html}
<p class="small"><a href="{u('/improvements/')}">All {len(PRS)} PRs, with impact →</a></p>

<h2>How to use this</h2>
<div class="grid grid-3">
  <div class="card"><span class="kicker">01</span><h3>Pick the hardware</h3>
    <p>Start at <a href="{u('/rigs/')}">Rigs</a>. The GPU sets the ceiling — VRAM decides context,
    quant and whether an MoE has to spill experts to CPU.</p></div>
  <div class="card"><span class="kicker">02</span><h3>Filter by what you need</h3>
    <p>Vision, MoE, reasoning, uncensored, context length, quant family. The
    <a href="{u('/models/')}">catalogue</a> filters on properties the entry actually has, not on
    marketing tags.</p></div>
  <div class="card"><span class="kicker">03</span><h3>Copy the entry</h3>
    <p>Each model page carries the exact llama-swap stanza and flag table. Change the paths, keep the
    shape. <a href="{u('/playbooks/')}">Playbooks</a> explains the conventions.</p></div>
</div>
"""
    return page("index.html", "llm-playbooks · self-hosted LLM configs, measured",
                "Deployed llama-swap configs for llama.cpp, vLLM and MLX across three rigs, with the flags, "
                "KV policy and llama-bench numbers for every model entry.", content, nav_key=None)


def build_models_index() -> dict:
    groups = [
        ("rig", "Rig", [(r["slug"], RIG_SHORT.get(r["slug"], r["name"])) for r in RIGS]),
        ("eng", "Engine", [("llamacpp", "llama.cpp"), ("vllm", "vLLM"), ("mlx", "MLX"),
                            ("applefm", "Apple FM"), ("other", "other")]),
        ("feat", "Capability", [("vision", "Vision"), ("moe", "MoE"), ("mtp", "MTP"),
                                ("thinking", "Reasoning"), ("uncensored", "Uncensored"),
                                ("image", "Image gen")]),
        ("q", "Quant", [("Q8", "Q8"), ("BF16", "BF16/FP16"), ("Q6", "Q6"), ("Q4", "Q4"),
                        ("Q2", "Q2"), ("IQ3", "IQ3"), ("IQ2", "IQ2"), ("IQ1", "IQ1"),
                        ("IQ4", "IQ4"), ("GPTQ", "GPTQ"), ("NVFP4", "NVFP4"), ("MLX", "MLX"),
                        ("other", "unlisted"), ("unknown", "unknown")]),
        ("size", "Scale", [("small", "≤9B"), ("mid", "10–30B"), ("large", "31–70B"),
                           ("xl", "70B+"), ("unknown", "unstated")]),
        ("ctx", "Context", [("short", "≤32k"), ("long", "33–131k"), ("huge", "131k+"),
                            ("unknown", "unstated")]),
    ]
    alive = set()
    for e in ENTRIES:
        alive.add(("rig", e["rig"]))
        alive.add(("eng", e["engine_family"]))
        alive.add(("q", e["quant_family"]))
        alive.add(("size", e["size"].replace("size-", "")))
        alive.add(("ctx", e["ctx_class"].replace("ctx-", "")))
        for f in e["features"]:
            alive.add(("feat", f))

    chips_html = ""
    for group, label, values in groups:
        values = [(v, t) for v, t in values if (group, v) in alive]
        chips = "".join(
            f'<button class="chip" data-group="{group}" data-value="{esc(v)}" aria-pressed="false">'
            f'{esc(text)}<span class="n"></span></button>'
            for v, text in values)
        chips_html += f'<div class="filter-row"><span class="filter-label">{esc(label)}</span>{chips}</div>'

    rows = []
    for e in ENTRIES:
        data_tags = " ".join(
            [f"rig:{e['rig']}", f"eng:{e['engine_family']}", f"q:{e['quant_family']}",
             f"size:{e['size'].replace('size-', '')}", f"ctx:{e['ctx_class'].replace('ctx-', '')}"]
            + [f"feat:{t}" for t in e["features"] if t in TAG_LABEL])
        search_blob = " ".join([e["display"], e["slug"], e["rig_name"], e["quant"],
                                e["params"], e["type"], short_rig(e)]).lower()

        def cell(v, cls=""):
            return f'<td class="num {cls}" data-val="{v if v is not None else ""}">{num(v) if v is not None else "—"}</td>'

        rows.append(f"""<tr data-entry data-tags="{esc(data_tags)}" data-search="{esc(search_blob)}">
<td class="name" data-val="{esc(e['display'])}"><a href="{model_url(e)}">{esc(e['display'])}</a>
  <div class="tag-row">{tag_pills(e['tags'])}</div></td>
<td class="mono nowrap">{esc(short_rig(e))}</td>
<td class="mono nowrap">{esc(engine_label(e))}</td>
<td class="mono">{esc(e['quant'].split(',')[0].split(' (')[0])}</td>
<td class="num" data-val="{e['context'] or ''}">{num(e['context']) if e['context'] else '—'}</td>
{cell(bench_of(e, 'pp_9k'))}
{cell(bench_of(e, 'tg_9k'), 'tg')}
</tr>""")

    content = f"""
<span class="eyebrow">catalogue</span>
<h1>Model entries</h1>
<p class="lede">One row per deployed llama-swap entry. The same weights appear more than once when a
different quant, KV dtype or context size was the point — compare the rows rather than the names.
Entries without <code>pp</code>/<code>tg</code> numbers were served but never benched.</p>

<div class="filters">
  <div class="filter-row">
    <input class="search" data-search type="search" placeholder="search model, quant, rig, type…" aria-label="Search entries">
    <button class="chip" data-clear>clear</button>
  </div>
  {chips_html}
</div>

<p class="result-line" data-count></p>

<div class="table-wrap" data-catalogue>
<table data-sortable>
  <thead><tr>
    <th data-sortby data-type="text">Entry</th><th>Rig</th><th>Engine</th><th>Quant</th>
    <th class="num" data-sortby data-type="number">Ctx</th>
    <th class="num" data-sortby data-type="number">pp @9k</th>
    <th class="num" data-sortby data-type="number">tg @9k</th>
  </tr></thead>
  <tbody>
    {''.join(rows)}
  </tbody>
</table>
<p class="empty" data-empty hidden>No entry matches those filters. Drop one.</p>
</div>

<div class="note">
  <p><code>pp @9k</code> and <code>tg @9k</code> are the shallow llama-bench rows at a ~9k prompt.
  They are the right column to sort by when you want to know what a model feels like on a chat turn;
  they are the wrong column to quote for a 200k-token retrieval job — use
  <a href="{u('/benchmarks/')}">the full benchmark tables</a>, which keep <code>@max</code> next to
  <code>@9k</code>.</p>
</div>
"""
    return page("models/index.html", "Model catalogue · llm-playbooks",
                f"{len(ENTRIES)} deployed model entries across three rigs, filterable by rig, engine, "
                "capability, quant, scale and context, with prompt-processing and decode numbers.",
                content, nav_key="/models/")


def build_model_pages() -> list[dict]:
    out = []
    for e in ENTRIES:
        b = e["bench"]
        bench_html = ""
        if b:
            tiles = []
            for key, label, kind, note in [
                ("pp_9k", "pp @9k", "pp", "prompt processing, shallow"),
                ("pp_max", "pp @max", "pp", f"prompt processing, {b.get('pp_max_ctx') or 'deep'}"),
                ("tg_9k", "tg @9k", "tg", "decode, shallow"),
                ("tg_max", "tg @max", "tg", "decode, deep context"),
            ]:
                v = b.get(key)
                if v is None:
                    continue
                tiles.append(f'<div class="b"><div class="k">{esc(label)}</div>'
                             f'<div class="n">{num(v, 1 if v != int(v) else 0)}<u>tok/s</u></div>'
                             f'<div class="t">{esc(note)}</div></div>')
            bench_html = (f'<h2>Measured</h2><div class="bench">{"".join(tiles)}</div>'
                          f'<p class="small dim">llama-bench rows from the card'
                          f'{" · " + e["measured_note"] if e["measured_note"] else ""}.</p>')
        else:
            bench_html = ('<h2>Measured</h2><div class="note"><p>No llama-bench row is recorded for '
                          'this entry. It is deployed and serving; it was simply never benched — the '
                          'absence is not a performance claim.</p></div>')

        specs = [
            ("Parameters", e["params"] or "not recorded"),
            ("Type", e["type"] or "not recorded"),
            ("Quant", e["quant"] or "not recorded"),
            ("KV cache", e["kv"] or "not recorded"),
            ("Context", e["context_raw"] or "not recorded"),
            ("Runtime", e["runtime"] or engine_label(e)),
            ("Gateway ttl", f"{e['ttl']}s" if e["ttl"] else "not recorded"),
            ("Chat template", e["template"] or "not recorded"),
        ]
        if e["batch"]:
            specs.append(("Batch", e["batch"]))
        if e["reasoning"]:
            specs.append(("Reasoning", e["reasoning"]))
        specs_html = "".join(
            f'<div class="spec"><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in specs)

        flags_rows = "".join(
            f'<tr><td class="mono">{esc(c["flag"])}</td><td class="mono">{esc(c["value"] or "(flag)")}</td>'
            f'<td>{esc(c["desc"])}</td></tr>' for c in e["cmd"])
        env_html = ""
        if e["env"]:
            env_html = ('<h2>Environment</h2><div class="table-wrap"><table><thead><tr>'
                        '<th>Variable</th><th>Value</th></tr></thead><tbody>' + "".join(
                            f'<tr><td class="mono">{esc(k)}</td><td class="mono">{esc(v)}</td></tr>'
                            for k, v in e["env"].items()) + "</tbody></table></div>")

        notes_html = ""
        if e["notes"]:
            notes_html = "<h2>Notes</h2><ul>" + "".join(
                f"<li>{render_md(n, e['repo_path'])}</li>" for n in e["notes"]) + "</ul>"

        pricing = ""
        if e["price"]:
            pricing = (f'<div class="spec"><dt>Gateway pricing /1M</dt><dd>in ${e["price"]["input"]:g} · '
                       f'out ${e["price"]["output"]:g}</dd></div>')

        content = f"""
<nav class="crumbs" aria-label="Breadcrumb"><a href="{u('/models/')}">catalogue</a><span>/</span>
<a href="{rig_url(e['rig'])}">{esc(short_rig(e))}</a><span>/</span>{esc(e['slug'])}</nav>

<header class="detail-head">
  <h1>{esc(e['display'])}</h1>
  <div class="sub">{esc(e['rig_name'])} · {esc(engine_label(e))} · entry <code>{esc(e['slug'])}</code></div>
  <div class="tag-row">{tag_pills(e['tags'])}</div>
</header>

<div class="specs">{specs_html}{pricing}</div>

{bench_html}

<h2>Flags in this entry</h2>
<p>The deployed invocation, flag by flag. Values are what the gateway passes on this rig — the
<code>${{PORT}}</code> and path macros resolve at start.</p>
<div class="table-wrap">
<table><thead><tr><th>Flag</th><th>Value</th><th>What it does here</th></tr></thead>
<tbody>{flags_rows}</tbody></table>
</div>
{env_html}
{notes_html}

<h2>Config</h2>
<details>
  <summary>llama-swap stanza as deployed (paths redacted)</summary>
  <pre><code>{esc(e['yaml_config'])}</code></pre>
</details>

<p class="small dim">Source file: <a href="{BLOB}/{e['repo_path']}" rel="noopener">{esc(e['repo_path'])}</a>
{(" · weights: <a href='%s' rel='noopener'>%s</a>" % (esc(e['source']), esc(e['source']))) if e['source'] else ""}</p>
"""
        out.append(page(f"models/{e['rig']}/{e['slug']}/index.html", f"{e['display']} · llm-playbooks",
                        f"{e['display']} on {short_rig(e)}: {e['quant']}, {e['context'] or '—'} context, "
                        f"{engine_label(e)} flags and llama-bench numbers.",
                        content, nav_key="/models/"))
    return out


def build_rigs() -> list[dict]:
    out = []
    cards_html = ""
    for r in RIGS:
        es = BY_RIG[r["slug"]]
        merged = len([p for p in r["prs"] if "merged" in p["state"]])
        cards_html += f"""<a class="card" href="{rig_url(r['slug'])}">
<span class="kicker">{esc(short_rig({'rig': r['slug'], 'rig_name': r['name']}))}</span>
<h3>{esc(r['name'])}</h3>
<p>{esc(r['vram'])}</p>
<span class="count">{len(es)} entries · {merged} upstream fixes →</span></a>"""

    content = f"""
<span class="eyebrow">hardware</span>
<h1>Rigs</h1>
<p class="lede">Three machines carry every entry in the catalogue: an Intel Arc Pro B70 on SYCL, an
NVIDIA RTX PRO 5000 on CUDA, and an Apple M4 Max on Metal and MLX. Each page carries the card's
backend, VRAM, gateway settings and macros, roster, and the upstream work it produced.</p>

<div class="grid grid-3">{cards_html}</div>

<div class="note acc">
  <p><strong>Numbers do not cross rigs.</strong> A 27B at Q4 on 32 GB of SYCL is not the same
  proposition as the same model at Q8 on 48 GB of CUDA. Compare rows inside a rig; compare
  <em>ratios</em> between rigs.</p>
</div>
"""
    out.append(page("rigs/index.html", "Rigs · llm-playbooks",
                    "The three inference rigs behind the catalogue: Intel Arc Pro B70 (SYCL), NVIDIA RTX PRO 5000 "
                    "(CUDA) and Apple M4 Max (Metal/MLX), with backends, VRAM and rosters.",
                    content, nav_key="/rigs/"))

    for r in RIGS:
        es = BY_RIG[r["slug"]]
        gw = "".join(f'<tr><td class="mono">{esc(c[0].strip("`"))}</td>'
                     f'<td class="mono">{esc(c[1])}</td><td>{esc(c[2])}</td></tr>'
                     for c in r["gateway"] if len(c) >= 3)
        gw_html = ""
        if gw:
            gw_html = (f'<h2>Gateway settings</h2><div class="table-wrap"><table><thead><tr>'
                       f'<th>Key</th><th>Value</th><th>Meaning</th></tr></thead><tbody>{gw}</tbody></table></div>')
        macros = "".join(f'<tr><td class="mono">{esc(c[0].strip("`"))}</td>'
                         f'<td class="mono">{esc(c[1])}</td></tr>'
                         for c in r["macros"] if len(c) >= 2)
        macros_html = ""
        if macros:
            macros_html = (f'<details><summary>Path macros ({len(r["macros"])})</summary>'
                           f'<div class="table-wrap"><table><thead><tr><th>Macro</th><th>Resolves to</th>'
                           f'</tr></thead><tbody>{macros}</tbody></table></div></details>')

        roster = "".join(
            f'<tr><td class="name" data-val="{esc(e["display"])}"><a href="{model_url(e)}">{esc(e["display"])}</a></td>'
            f'<td class="mono">{esc(engine_label(e))}</td>'
            f'<td class="mono">{esc(e["quant"].split(", ")[0])}</td>'
            f'<td class="num">{num(e["context"]) if e["context"] else "—"}</td>'
            f'<td class="num" data-val="{bench_of(e,"pp_9k") or ""}">{num(bench_of(e,"pp_9k")) or "—"}</td>'
            f'<td class="num" data-val="{bench_of(e,"tg_9k") or ""}">{num(bench_of(e,"tg_9k")) or "—"}</td></tr>'
            for e in sorted(es, key=lambda x: -(x["bench"].get("tg_9k") or -1)))

        pr_html = ""
        for pr in r["prs"]:
            p = PR_BY_NUM.get((pr["repo"], pr["number"]))
            if not p:
                continue
            badge = pill("merged", "ok") if p["merged"] else pill("open" if p["state"] == "open" else "closed", "open")
            pr_html += (f'<div class="pr"><div class="pr-top"><span class="repo">{esc(p["repo"])}</span>'
                        f'<a class="num" href="{esc(p["url"])}" rel="noopener">#{p["number"]}</a>'
                        f'<h3>{esc(p["title"])}</h3>{badge}</div>'
                        f'<p class="pr-impact">{esc(IMPACT.get((pr["repo"], pr["number"]), ""))}</p></div>')
        if pr_html:
            pr_html = f"<h2>Upstream work from this rig</h2>{pr_html}"

        content = f"""
<nav class="crumbs" aria-label="Breadcrumb"><a href="{u('/rigs/')}">rigs</a><span>/</span>{esc(r['name'])}</nav>
<header class="detail-head">
  <h1>{esc(r['name'])}</h1>
  <div class="sub">{esc(r['backend'])}</div>
</header>

<div class="specs">
  <div class="spec"><dt>VRAM</dt><dd>{esc(r['vram'])}</dd></div>
  <div class="spec"><dt>Entries</dt><dd>{len(es)}</dd></div>
  <div class="spec"><dt>Measured</dt><dd>{len([e for e in es if e['bench']])}</dd></div>
  <div class="spec"><dt>Upstream PRs</dt><dd>{len(r['prs'])}</dd></div>
</div>

{gw_html}
{macros_html}

<h2>Roster</h2>
<p class="small dim">Sorted by shallow decode speed. Dashes are entries with no bench row.</p>
<div class="table-wrap"><table data-sortable>
<thead><tr><th data-sortby data-type="text">Entry</th><th>Engine</th><th>Quant</th>
<th class="num">Ctx</th><th class="num" data-sortby data-type="number">pp @9k</th>
<th class="num" data-sortby data-type="number">tg @9k</th></tr></thead>
<tbody>{roster}</tbody></table></div>

{pr_html}

<p class="small dim">Card source: <a href="{BLOB}/cards/{r['slug']}/README.md" rel="noopener">
cards/{esc(r['slug'])}/README.md</a></p>
"""
        out.append(page(f"rigs/{r['slug']}/index.html", f"{r['name']} · llm-playbooks",
                        f"{r['name']}: {r['backend']}, {len(es)} deployed entries and the upstream fixes "
                        f"the rig produced.", content, nav_key="/rigs/"))
    return out


def build_benchmarks() -> dict:
    sections = ""
    for r in RIGS:
        rows_e = [e for e in BY_RIG[r["slug"]] if e["bench"]]
        if not rows_e:
            continue
        rows_e.sort(key=lambda e: -(e["bench"].get("tg_9k") or 0))
        top = max([e["bench"].get("tg_9k") or 0 for e in rows_e] + [1])
        rows = ""
        for e in rows_e:
            b = e["bench"]
            tg = b.get("tg_9k") or 0
            pct = max(2, round(100 * tg / top))
            rows += f"""<tr>
<td class="name" data-val="{esc(e['display'])}"><a href="{model_url(e)}">{esc(e['display'])}</a></td>
<td class="mono">{esc(e['quant'].split(',')[0].split(' (')[0])}</td>
<td class="num">{num(e['context']) if e['context'] else '—'}</td>
<td class="num" data-val="{b.get('pp_9k','')}">{num(b.get('pp_9k')) or '—'}</td>
<td class="num" data-val="{b.get('pp_max','')}">{num(b.get('pp_max')) or '—'} <span class="dim small">{esc(b.get('pp_max_ctx',''))}</span></td>
<td class="num" data-val="{b.get('tg_9k','')}">{num(b.get('tg_9k')) or '—'}</td>
<td class="num" data-val="{b.get('tg_max','')}">{num(b.get('tg_max')) or '—'}</td>
<td style="width:16%"><div class="bar"><i style="width:{pct}%"></i></div></td>
</tr>"""
        sections += f"""
<h2 id="rig-{esc(r['slug'])}">{esc(r['name'])}</h2>
<p class="small dim">{len(rows_e)} measured entries · sorted by shallow decode, click a column to re-sort.</p>
<div class="table-wrap"><table data-sortable>
<thead><tr><th data-sortby data-type="text">Entry</th><th>Quant</th><th class="num">Ctx</th>
<th class="num" data-sortby data-type="number">pp @9k</th>
<th class="num" data-sortby data-type="number">pp @max</th>
<th class="num" data-sortby data-type="number">tg @9k</th>
<th class="num" data-sortby data-type="number">tg @max</th><th></th></tr></thead>
<tbody>{rows}</tbody></table></div>
"""

    content = f"""
<span class="eyebrow">benchmarks</span>
<h1>tg and pp, per rig</h1>
<p class="lede">Prompt processing (<code>pp</code>) and token generation (<code>tg</code>) measured with
llama-bench on the card each entry runs on. Two depths per axis: <code>@9k</code> shallow, and
<code>@max</code> at ~98% of the configured window.</p>

<div class="note">
  <p><strong>Read the depth before the number.</strong> On a static-KV backend, decode slows as the
  cache grows; a <code>tg @max</code> row is the honest number for a long-context agent loop, and
  <code>tg @9k</code> is the honest number for a chat turn. Mixing an HTTP-gateway measurement with a
  llama-bench row is the other classic mistake — the gateway adds queueing and tokenize/detokenize
  time that llama-bench does not. Both are on the card; only one of them is comparable.</p>
  <p>Rows without numbers were deployed but never benched. They are simply absent here rather than
  guessed at.</p>
</div>

{sections}

<h2>What the columns mean</h2>
<div class="table-wrap"><table>
<thead><tr><th>Column</th><th>Meaning</th><th>Where it bites</th></tr></thead>
<tbody>
<tr><td class="mono">pp @9k</td><td>Prompt-processing tok/s with ~9k tokens already in context</td><td>Time to first token on a long chat turn</td></tr>
<tr><td class="mono">pp @max</td><td>Prompt processing near the configured context limit</td><td>Retrieval over a whole document, agent transcript replay</td></tr>
<tr><td class="mono">tg @9k</td><td>Decode tok/s at shallow context</td><td>Streaming speed with room left in the cache</td></tr>
<tr><td class="mono">tg @max</td><td>Decode tok/s at ~98% of <code>-c</code></td><td>Sustained speed late in a long run</td></tr>
</tbody></table></div>
"""
    return page("benchmarks/index.html", "Benchmarks · llm-playbooks",
                "llama-bench prompt-processing and token-generation tables for every measured entry, "
                "per rig, at shallow and deep context depth.",
                content, nav_key="/benchmarks/")


def build_flags() -> dict:
    by_group = collections.OrderedDict((name, []) for name, _ in FLAG_GROUPS)
    by_group["Engine-specific"] = []
    for flag, d in FLAG_USE.items():
        by_group[flag_group(flag)].append((flag, d))

    total_uses = sum(d["count"] for d in FLAG_USE.values())

    def entry_share(d):
        return round(100 * len({e["id"] for e in d["entries"]}) / len(ENTRIES))
    sections = ""
    for group, items in by_group.items():
        if not items:
            continue
        items.sort(key=lambda kv: (-kv[1]["count"], kv[0]))
        rows = ""
        for flag, d in items:
            vals = " · ".join(f"<code>{esc(v)}</code>{f' ×{n}' if n > 1 else ''}"
                              for v, n in d["values"].most_common(4))
            more = f' <span class="dim">+{len(d["values"]) - 4}</span>' if len(d["values"]) > 4 else ""
            desc = d["desc"].most_common(1)[0][0] if d["desc"] else ""
            share = entry_share(d)
            rows += (f'<tr><td class="mono">{esc(flag)}</td>'
                     f'<td class="num" data-val="{d["count"]}">{d["count"]}</td>'
                     f'<td class="num dim">{share}%</td>'
                     f'<td class="mono small">{vals}{more}</td><td>{esc(desc)}</td></tr>')
        sections += f"""
<h2 id="{esc(group.lower().replace(' ', '-').replace('&', 'and').replace('--', '-'))}">{esc(group)}</h2>
<div class="table-wrap"><table data-sortable>
<thead><tr><th data-sortby data-type="text">Flag</th>
<th class="num" data-sortby data-type="number">Entries</th><th class="num">of all</th>
<th>Values used</th><th>What it does here</th></tr></thead>
<tbody>{rows}</tbody></table></div>
"""

    content = f"""
<span class="eyebrow">reference</span>
<h1>Flags these servers actually pass</h1>
<p class="lede">{len(FLAG_USE)} distinct flags across {ENTRIES_WITH_FLAGS} engine invocations on three
backends. Every row is a flag that appears in a deployed stanza, with the values it was given and the
description recorded next to it — not a copy of <code>--help</code>.</p>

<div class="stats">
  <div class="stat"><b>{len(FLAG_USE)}</b><span>flags in use</span></div>
  <div class="stat"><b>{total_uses}</b><span>flag instances</span></div>
  <div class="stat"><b>{ENTRIES_WITH_FLAGS}</b><span>engine invocations</span></div>
  <div class="stat"><b>{len([g for g in by_group.values() if g])}</b><span>groups</span></div>
</div>

<div class="note">
  <p><strong>The boring flags are the interesting ones.</strong> <code>--host 127.0.0.1</code> and
  <code>--port ${{PORT}}</code> appear on {FLAG_USE['--host']['count']} of these entries: the backend never
  faces the network, the gateway owns the port. <code>-ngl 999</code> appears on all
  {FLAG_USE['-ngl']['count']} llama.cpp invocations — offload everything and let the runtime decide
  where the weights land, instead of hand-computing a layer count per model.</p>
</div>

{sections}

<div class="note acc">
  <p><strong>On <code>tg</code> and <code>pp</code> values:</strong> the flags change them, and the
  card records both. <code>-ub</code>/<code>-b</code> move <code>pp</code>
  (<code>-ub</code> appears {FLAG_USE.get('-ub', {'count': 0})['count']} times, tuned per model);
  <code>--cache-type-k/v</code> and <code>-c</code> move <code>tg</code> at depth. Where a flag was
  chosen because of a measurement, the number is in that entry's notes and on
  <a href="{u('/benchmarks/')}">benchmarks</a>.</p>
</div>

<p class="small dim">Gateway-side options (<code>ttl</code>, <code>checkEndpoint</code>,
<code>pricing</code>, <code>groups</code>) are documented per rig on the
<a href="{u('/rigs/')}">rig pages</a>, since they belong to llama-swap rather than the engine.</p>
"""
    return page("flags/index.html", "llama.cpp flag reference · llm-playbooks",
                f"All {len(FLAG_USE)} engine flags used across the deployed entries, with the values each "
                "entry passed, how often they appear, and what they buy.",
                content, nav_key="/flags/")


def tool_fleet(fm: dict) -> dict:
    fleet = fm.get("fleet") or {}
    es = []
    if fleet.get("gateway"):
        es = ENTRIES
    elif fleet.get("engine"):
        es = [e for e in ENTRIES if e["engine_family"] == fleet["engine"]]
    elif fleet.get("inference_contains"):
        needle = fleet["inference_contains"].lower()
        es = [e for e in ENTRIES if needle in (e["inference"] + " " + e["runtime"]).lower()]
    return {"entries": es, "rigs": sorted({e["rig"] for e in es})}


def build_tools() -> list[dict]:
    out = []
    cards_html = ""
    for slug, doc in TOOLS.items():
        fm = doc["fm"]
        fleet = tool_fleet(fm)
        n = len(fleet["entries"])
        fleet_cfg = fm.get("fleet") or {}
        count = ("every entry" if fleet_cfg.get("gateway") and n
                 else f"{n} entries" if n else fm.get("count_label", "not in this fleet"))
        cards_html += f"""<a class="card" href="{tool_url(slug)}">
<span class="kicker">{esc(fm.get('role', 'tool'))}</span>
<h3>{esc(fm.get('title', slug))}</h3>
<p>{esc(fm.get('tagline', ''))}</p>
<span class="count">{esc(count)} →</span></a>"""

    merged = {r: len([p for p in PRS if p["repo"] == r and p["merged"]]) for r in {p["repo"] for p in PRS}}
    content = f"""
<span class="eyebrow">stack</span>
<h1>The pieces around the models</h1>
<p class="lede">An engine turns weights into tokens; a gateway keeps several engines alive behind one
port; a client is what you type into. These are the ones in this fleet, plus the shortest-path
alternatives — each page says which is which.</p>

<div class="grid grid-3">{cards_html}</div>

<div class="note">
  <p><strong>What this fleet runs:</strong> llama-swap in front, llama.cpp SYCL / CUDA / Metal behind it
  for {len([e for e in ENTRIES if e['engine_family'] == 'llamacpp'])} entries, vLLM for
  {len([e for e in ENTRIES if e['engine_family'] == 'vllm'])}, MLX for
  {len([e for e in ENTRIES if e['engine_family'] == 'mlx'])}, plus an image server and one Apple
  Foundation Models entry. Everything speaks the same OpenAI-compatible API, which is why the gateway
  can swap them.</p>
</div>

<h2>Upstream contributions by repository</h2>
<div class="table-wrap"><table><thead><tr><th>Repository</th><th class="num">PRs</th><th class="num">Merged</th></tr></thead>
<tbody>{''.join(f'<tr><td class="mono">{esc(r)}</td><td class="num">{len([p for p in PRS if p["repo"] == r])}</td><td class="num">{merged[r]}</td></tr>' for r in sorted(merged))}</tbody>
</table></div>
<p class="small"><a href="{u('/improvements/')}">Read what each one changed →</a></p>
"""
    out.append(page("tools/index.html", "Stack · llm-playbooks",
                    "The engines, gateways, measurement tools and clients used around these deployments, "
                    "and where each appears in the fleet.",
                    content, nav_key="/tools/"))

    for slug, doc in TOOLS.items():
        fm = doc["fm"]
        fleet = tool_fleet(fm)
        es = fleet["entries"]
        body = render_md(doc["body"], doc["repo_path"])
        fleet_html = ""
        if fm.get("fleet"):
            if es:
                sample = "".join(
                    f'<li><a href="{model_url(e)}">{esc(e["display"])}</a> '
                    f'<span class="dim">— {esc(short_rig(e))}</span></li>'
                    for e in es[:6])
                more = (f'<li class="dim">+{len(es) - 6} more in the catalogue</li>'
                        if len(es) > 6 else "")
                fleet_html = f"""
<h2>In this fleet</h2>
<p>{len(es)} of the {len(ENTRIES)} entries use it, across
{len(fleet['rigs'])} rig{'s' if len(fleet['rigs']) > 1 else ''}.</p>
<ul>{sample}{more}</ul>"""
            else:
                fleet_html = ('<div class="note"><p>Listed as context, not as part of this fleet: nothing '
                              'in <code>cards/</code> runs it today.</p></div>')

        links = []
        if fm.get("repo"):
            links.append(f'<a href="{esc(fm["repo"])}" rel="noopener">source ↗</a>')
        if fm.get("docs"):
            links.append(f'<a href="{esc(fm["docs"])}" rel="noopener">docs ↗</a>')
        links_html = " · ".join(links)

        content = f"""
<nav class="crumbs" aria-label="Breadcrumb"><a href="{u('/tools/')}">stack</a><span>/</span>{esc(fm.get('title', slug))}</nav>
<header class="detail-head">
  <h1>{esc(fm.get('title', slug))}</h1>
  <div class="sub">{esc(fm.get('role', ''))} {('· ' + links_html) if links_html else ''}</div>
</header>

<div class="prose">
{body}
{fleet_html}
</div>
"""
        out.append(page(f"tools/{slug}/index.html", f"{fm.get('title', slug)} · llm-playbooks",
                        fm.get("tagline", fm.get("title", slug)), content, nav_key="/tools/"))
    return out


def build_improvements() -> dict:
    repos = sorted({p["repo"] for p in PRS})
    chips = "".join(
        f'<button class="chip" data-group="repo" data-value="{esc(r)}" aria-pressed="false">'
        f'{esc(r.split("/")[1])}<span class="n"></span></button>' for r in repos)
    chips += ('<button class="chip" data-group="state" data-value="merged" aria-pressed="false">'
              'merged<span class="n"></span></button>'
              '<button class="chip" data-group="state" data-value="open" aria-pressed="false">'
              'open / unmerged<span class="n"></span></button>')

    rows = ""
    for p in sorted(PRS, key=lambda x: (not x["merged"], -(x["number"]))):
        state = "merged" if p["merged"] else "open"
        when = (p["merged_at"] or p["created_at"] or "")[:10]
        adds, dels, files = p.get("additions"), p.get("deletions"), p.get("changed_files")
        delta = f"+{adds} / −{dels} · {files} files" if adds is not None else ""
        badge = pill("merged", "ok") if p["merged"] else pill("open" if p["state"] == "open" else "closed", "open")
        rows += f"""<div class="pr" data-entry data-tags="repo:{esc(p['repo'])} state:{state}"
  data-search="{esc((p['repo'] + ' ' + p['title'] + ' ' + IMPACT.get((p['repo'], p['number']), '')).lower())}">
  <div class="pr-top"><span class="repo">{esc(p['repo'])}</span>
    <a class="num" href="{esc(p['url'])}" rel="noopener">#{p['number']}</a>
    <h3>{esc(p['title'])}</h3>{badge}</div>
  <p class="pr-impact">{esc(IMPACT.get((p['repo'], p['number']), ''))}</p>
  <div class="pr-meta"><span>{esc(when)}</span><span>{esc(delta)}</span></div>
</div>"""

    content = f"""
<span class="eyebrow">upstream</span>
<h1>Fixes that came out of these rigs</h1>
<p class="lede">{len(PRS)} pull requests authored against llama.cpp and llama-swap from running this
fleet: {len(MERGED)} merged, {len(OPEN_PRS)} still open or closed unmerged. The impact line under each
title is the measurement from the card that motivated it, not a restatement of the commit message.</p>

<div class="stats">
  <div class="stat"><b>{len(MERGED)}</b><span>merged</span></div>
  <div class="stat"><b>{len(OPEN_PRS)}</b><span>open / closed</span></div>
  <div class="stat"><b>{sum((p.get('additions') or 0) for p in PRS):,}</b><span>lines added</span></div>
  <div class="stat"><b>{sum(1 for p in PRS if p['repo'].endswith('llama.cpp'))}</b><span>in llama.cpp</span></div>
</div>

<div class="filters">
  <div class="filter-row">
    <input class="search" data-search type="search" placeholder="search a PR…" aria-label="Search PRs">
    <button class="chip" data-clear>clear</button>
  </div>
  <div class="filter-row"><span class="filter-label">Repository / state</span>{chips}</div>
</div>
<p class="result-line" data-count></p>
<div data-catalogue>{rows}<p class="empty" data-empty hidden>Nothing matches.</p></div>

<h2>How these get found</h2>
<p>None of this starts with reading the kernel. It starts with a model that should run at a given
context and does not: one number on a card is wrong, the profile says the time is in a kernel nobody
tuned for this shape, and the fix is whatever makes the card's claim true. That is why the entries
carry both the config and the measurement — the config is the reproducer.</p>
<p>State, dates and diff sizes on this page come from a snapshot of the GitHub API, not from the
cards, so a PR that landed upstream after its card was written shows as merged here. Refresh it with
<code>python3 tools/refresh_prs.py</code>.</p>
"""
    return page("improvements/index.html", "Upstream work · llm-playbooks",
                f"{len(PRS)} pull requests to llama.cpp and llama-swap from these deployments, "
                "with the measured impact behind each one.",
                content, nav_key="/improvements/")


def build_docs() -> list[dict]:
    out = []
    for slug, doc in DOCS.items():
        fm = doc["fm"]
        body = render_md(doc["body"], doc["repo_path"])
        content = f"""
<span class="eyebrow">{esc(fm.get('eyebrow', 'reference'))}</span>
<h1>{esc(fm.get('title', slug))}</h1>
<p class="lede">{esc(fm.get('tagline', ''))}</p>
<div class="prose">{body}</div>
"""
        out.append(page(f"{slug}/index.html", f"{fm.get('title', slug)} · llm-playbooks",
                        fm.get("tagline", fm.get("title", slug)), content,
                        nav_key=f"/{slug}/"))
    return out


def build_404() -> dict:
    content = f"""
<section class="hero">
  <span class="eyebrow">404</span>
  <h1>No such entry.</h1>
  <p class="lede">The page is not here. The catalogue, the flags and the benchmarks are.</p>
  <div class="hero-actions">
    <a class="btn btn-primary" href="{u('/models/')}">Catalogue →</a>
    <a class="btn" href="{u('/')}">Home</a>
  </div>
</section>
"""
    return page("404.html", "404 · llm-playbooks",
                "That page is not part of llm-playbooks. The model catalogue, the flag reference and the "
                "benchmark tables are one click away.", content)


# ------------------------------------------------------------------ audit

def audit(pages: list[dict]) -> None:
    problems = []

    # 1. one h1 per page, description length, unresolved tokens
    titles = collections.Counter()
    for p in pages:
        h = p["html"]
        n_h1 = len(re.findall(r"<h1[ >]", h))
        if n_h1 != 1:
            problems.append(f"{p['path']}: {n_h1} h1 elements")
        if len(p["desc"]) < 40:
            problems.append(f"{p['path']}: description too short ({len(p['desc'])} chars)")
        titles[p["title"]] += 1
    for t, n in titles.items():
        if n > 1:
            problems.append(f"duplicate title ({n}x): {t}")

    # 2. internal links and fragments
    ids = {}
    for p in pages:
        ids[p["canonical"]] = set(re.findall(r'\sid="([^"]+)"', p["html"]))
    files = {str(x.relative_to(OUT)) for x in OUT.rglob("*") if x.is_file()}

    def target_file(url_path: str) -> str:
        rel = url_path[len(BASE):] if url_path.startswith(BASE) else url_path.lstrip("/")
        rel = rel.split("?")[0]
        if rel == "" or rel.endswith("/"):
            return rel + "index.html"
        return rel

    for p in pages:
        for href in re.findall(r'href="([^"]+)"', p["html"]):
            if re.match(r"^(?:[a-z][a-z0-9+.-]*:|//)", href, re.I):
                continue
            path, _, frag = href.partition("#")
            path = path.split("?")[0]
            if not path:
                if frag and frag not in ids.get(p["canonical"], set()):
                    problems.append(f"{p['path']}: missing same-page anchor #{frag}")
                continue
            if not path.startswith(BASE):
                problems.append(f"{p['path']}: link without base path: {href}")
                continue
            tf = target_file(path)
            if tf not in files:
                problems.append(f"{p['path']}: broken link {href}")
                continue
            if frag:
                canon = canonical(tf[:-len("index.html")] if tf.endswith("index.html") else tf)
                if frag not in ids.get(canon, set()):
                    problems.append(f"{p['path']}: missing anchor #{frag} on {tf}")

    # 3. orphans: every page needs an inbound link from another page's <main>
    inbound = collections.Counter()
    for p in pages:
        main = re.search(r"<main[^>]*>(.*?)</main>", p["html"], re.S)
        body = main.group(1) if main else p["html"]
        for href in re.findall(r'href="([^"]+)"', body):
            if href.startswith(BASE) and not re.match(r"^(?:[a-z][a-z0-9+.-]*:)", href):
                tf = target_file(href.split("#")[0].split("?")[0])
                canon = canonical(tf[:-len("index.html")] if tf.endswith("index.html") else tf)
                inbound[canon] += 1
    for p in pages:
        if p["path"] == "index.html" or p["path"] == "404.html":
            continue
        if inbound[p["canonical"]] == 0:
            problems.append(f"{p['path']}: orphan (no inbound link from page content)")

    # 4. empty rendered bits that usually mean a parser miss
    for p in pages:
        for marker in ("{{", "}}"):
            if marker in p["html"]:
                problems.append(f"{p['path']}: suspicious literal {marker!r}")

    for p in pages:
        if re.search(r">(None|nan|NaN)<", p["html"]):
            problems.append(f"{p['path']}: literal None/nan in output")

    if problems:
        print("\nAUDIT FAILED:")
        for x in problems[:60]:
            print("  -", x)
        print(f"  ({len(problems)} problems)")
        raise SystemExit(1)
    print(f"audit ok: {len(pages)} pages, {len(files)} files, no broken links or orphans")


# ------------------------------------------------------------------- main

def load_docs() -> None:
    global TOOLS
    TOOLS = {}
    tmp: dict = {}
    for path in sorted((ROOT / "knowledge" / "tools").glob("*.md")):
        fm, body = read_doc(path)
        slug = fm.get("slug") or path.stem
        tmp[slug] = {"fm": fm, "body": body,
                     "repo_path": str(path.relative_to(ROOT))}
    TOOLS = dict(sorted(tmp.items(), key=lambda kv: kv[1]["fm"].get("order", 99)))

    for path in sorted((ROOT / "knowledge").glob("*.md")):
        fm, body = read_doc(path)
        slug = fm.get("slug") or path.stem
        DOCS[slug] = {"fm": fm, "body": body,
                      "repo_path": str(path.relative_to(ROOT))}

    # page registry for relative-link rewriting: repo file -> site URL
    for slug, doc in TOOLS.items():
        PAGE_MAP[doc["repo_path"]] = tool_url(slug)
    for slug, doc in DOCS.items():
        PAGE_MAP[doc["repo_path"]] = u(f"/{slug}/")
    for r in RIGS:
        PAGE_MAP[f"cards/{r['slug']}/README.md"] = rig_url(r["slug"])
    for e in ENTRIES:
        PAGE_MAP[e["repo_path"]] = model_url(e)
    PAGE_MAP["README.md"] = u("/playbooks/")


def main() -> None:
    global ASSETS
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    load_docs()

    css = (SITE / "static" / "site.css").read_bytes()
    js = (SITE / "static" / "app.js").read_bytes()
    ASSETS = {"css": fingerprint("site", css, "css"), "js": fingerprint("app", js, "js")}

    pages = [build_home()]
    pages.append(build_models_index())
    pages.extend(build_model_pages())
    pages.extend(build_rigs())
    pages.append(build_benchmarks())
    pages.append(build_flags())
    pages.extend(build_tools())
    pages.append(build_improvements())
    pages.extend(build_docs())
    pages.append(build_404())

    (OUT / ".nojekyll").write_text("")
    sitemap = "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">\n"
    for p in pages:
        if p["path"] == "404.html":
            continue
        sitemap += f"<url><loc>{esc(p['canonical'])}</loc></url>\n"
    sitemap += "</urlset>\n"
    (OUT / "sitemap.xml").write_text(sitemap)
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}sitemap.xml\n")

    audit(pages)
    print(f"built {len(pages)} pages into {OUT} (base {BASE}, site {SITE_URL})")


if __name__ == "__main__":
    main()
