"""Parse the cards/ tree into structured entries.

Every number the site shows about a model comes from these files. Nothing is
invented here: unknown fields become None and are rendered as "not recorded".
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

import yaml

RIG_ORDER = ["intel-arc-pro-b70-sycl", "nvidia-rtx-pro-5000-48gb-cuda", "apple-m4-max-128gb-unified"]


def _bullets(block: str) -> list[tuple[str, str]]:
    out = []
    for line in block.splitlines():
        line = line.replace("**", "")
        m = re.match(r"^-\s+([A-Za-z][A-Za-z0-9 /_\-]*?):\s*(.*)$", line)
        if m:
            out.append((m.group(1).strip(), m.group(2).strip()))
    return out


def _sections(md: str) -> dict[str, str]:
    """Split on level-2 headings. Returns {heading_text: body}."""
    parts = re.split(r"^##\s+(.+)$", md, flags=re.M)
    secs = {}
    for i in range(1, len(parts), 2):
        secs[parts[i].strip()] = parts[i + 1]
    return secs


def _table(block: str) -> list[list[str]]:
    rows = []
    for line in block.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
            continue
        rows.append(cells)
    return rows[1:] if rows else []


def _num(s: str):
    m = re.search(r"-?\d+(?:\.\d+)?", s.replace(",", ""))
    return float(m.group()) if m else None


def parse_entry(path: Path, rig_slug: str, rig: dict) -> dict:
    md = path.read_text(encoding="utf-8")
    secs = _sections(md)
    title = re.search(r"^#\s+(.+)$", md, re.M).group(1).strip()

    head = re.search(r"^\*\*Card:\*\*\s*(.+?)\s*\|\s*\*\*Engine:\*\*\s*(.+?)\s*$", md, re.M)
    card_label = head.group(1).strip() if head else rig["name"]
    engine = head.group(2).strip() if head else "llama.cpp"

    disp = re.search(r"^\*\*Display name:\*\*\s*(.+?)\s*$", md, re.M)
    display = disp.group(1).strip() if disp else title

    summary = dict(_bullets(secs.get("Model card summary (from the deployed config)", "")))
    gw = dict(_bullets(secs.get("llama-swap entry", "")))
    env = dict(_bullets(secs.get("env parameters", "")))

    cmd = []
    for cells in _table(secs.get("cmd parameters (this entry's engine invocation)", "")):
        if len(cells) < 3:
            continue
        flag = cells[0].strip("`")
        cmd.append({
            "flag": flag,
            "value": cells[1].strip("`").strip(),
            "desc": cells[2],
        })

    bench_raw = {}
    for cells in _table(secs.get("Measured (llama-bench)", "")):
        if len(cells) >= 2:
            bench_raw[cells[0]] = cells[1]

    bench = {}
    for k, v in bench_raw.items():
        kl = k.lower()
        val = _num(v)
        if kl.startswith("pp"):
            bench["pp_max" if "max" in kl else "pp_9k"] = val
            if "max" in kl:
                ctx = re.search(r"\(([^)]*)\)", k)
                bench["pp_max_ctx"] = ctx.group(1) if ctx else ""
        elif kl.startswith("tg") or kl.startswith("eval") or "decode" in kl:
            bench["tg_max" if "max" in kl else "tg_9k"] = val

    notes = []
    notes_block = secs.get("Notes, incidents, upstream references", "")
    for line in notes_block.splitlines():
        s = line.strip()
        if s.startswith("- "):
            notes.append(s[2:].strip())
        elif s and notes:
            notes[-1] += " " + s

    yaml_config = ""
    m = re.search(r"```ya?ml\n(.*?)```", secs.get("Config block", ""), re.S)
    if m:
        yaml_config = m.group(1).rstrip()

    quant = summary.get("Quant", "")
    ctx_raw = summary.get("Context window", "")
    ctx = None
    m = re.match(r"(\d+)", ctx_raw.replace(",", ""))
    if m:
        ctx = int(m.group(1))

    params = summary.get("Parameter", "")
    ptype = summary.get("Type", "")
    source = summary.get("Source", "")
    if source:
        source = source.split()[0].strip("<>()[]")

    pricing = gw.get("pricing", "")
    price = {}
    if pricing:
        pm = re.search(r"'input':\s*([\d.]+).*?'output':\s*([\d.]+)", pricing)
        if pm:
            price = {"input": float(pm.group(1)), "output": float(pm.group(2))}

    return {
        "id": f"{rig_slug}/{path.stem}",
        "slug": path.stem,
        "title": title,
        "display": display,
        "rig": rig_slug,
        "rig_name": rig["name"],
        "rig_target": rig["target"],
        "card_label": card_label,
        "engine": engine,
        "engine_family": engine_family(engine),
        "runtime": summary.get("Engine", ""),
        "type": ptype,
        "params": params,
        "params_b": params_b(params, ptype, path.stem),
        "source": source,
        "inference": summary.get("Inference", ""),
        "quant": quant,
        "quant_family": quant_family(quant),
        "kv": summary.get("KV Cache", ""),
        "context": ctx,
        "context_raw": ctx_raw,
        "batch": summary.get("Batch", ""),
        "template": summary.get("Chat template", ""),
        "reasoning": summary.get("Reasoning", ""),
        "measured_note": summary.get("Measured", ""),
        "ttl": gw.get("ttl", "").strip("`"),
        "price": price,
        "check_endpoint": gw.get("checkEndpoint", "").strip("`"),
        "cmd": cmd,
        "env": env,
        "yaml_config": yaml_config,
        "bench": bench,
        "bench_raw": bench_raw,
        "notes": notes,
        "path": str(path),
        "repo_path": str(path).split("repo/", 1)[-1],
        "tags": [],
    }


def engine_family(engine: str) -> str:
    e = engine.lower()
    if e.startswith("mlx"):
        return "mlx"
    if e.startswith("vllm"):
        return "vllm"
    if e.startswith("llama.cpp"):
        return "llamacpp"
    if "foundation" in e:
        return "applefm"
    return "other"


def params_b(params: str, ptype: str, slug: str) -> float | None:
    for text in (params, ptype, slug):
        m = re.search(r"(\d+(?:\.\d+)?)\s*B\b", text or "")
        if m:
            return float(m.group(1))
        m = re.search(r"-(\d+(?:\.\d+)?)b\b", (slug or "").lower())
        if m:
            return float(m.group(1))
    return None


QUANT_PATTERNS = [
    ("IQ1", r"iq1"), ("IQ2", r"iq2"), ("IQ3", r"iq3"), ("IQ4", r"iq4"),
    ("Q2", r"\bq2"), ("Q3", r"\bq3"), ("Q4", r"\bq4"), ("Q5", r"\bq5"),
    ("Q6", r"\bq6"), ("Q8", r"\bq8"), ("BF16", r"bf16|f16\b"), ("FP16", r"fp16"),
    ("GPTQ", r"gptq"), ("MXFP4", r"mxfp4"), ("NVFP4", r"nvfp4"), ("MLX", r"mlx"),
]


def quant_family(quant: str) -> str:
    q = (quant or "").lower()
    if not q:
        return "unknown"
    best = None
    for name, pat in QUANT_PATTERNS:
        m = re.search(pat, q)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), name)
    return best[1] if best else "other"


FEATURES = [
    ("vision", lambda e: any(c["flag"] == "--mmproj" for c in e["cmd"])
        or bool(re.search(r"(?<!no )vision", e["type"] + " " + e["display"], re.I))),
    ("mtp", lambda e: "mtp" in (e["display"] + e["type"] + " " + e["quant"]).lower()
        or any("mtp" in c["value"].lower() for c in e["cmd"])),
    ("moe", lambda e: bool(re.search(r"\bMoE\b|-\d+(?:\.\d+)?B-A\d", e["type"] + " " + e["params"], re.I))
        or "-a3b" in e["slug"] or "-a4b" in e["slug"]),
    ("thinking", lambda e: bool(re.search(r"think|reason", e["display"] + " " + e["type"] + " " + e["reasoning"], re.I))),
    ("uncensored", lambda e: bool(re.search(r"uncensor|abliterat|obliterat", e["display"] + " " + e["type"] + " " + e["slug"], re.I))),
    ("image", lambda e: bool(re.search(r"image generation|diffusion", e["type"], re.I))),
    ("spec-decode", lambda e: any(c["flag"] == "--spec-type" for c in e["cmd"])),
    ("tuned", lambda e: any("self-quant" in (e["quant"] + " " + e["params"]).lower() for _ in [0])),
]


def load(root: Path) -> dict:
    cards_dir = root / "cards"
    rigs, entries = [], []
    for d in sorted(cards_dir.iterdir()):
        if not d.is_dir():
            continue
        readme = d / "README.md"
        md = readme.read_text(encoding="utf-8") if readme.exists() else ""
        name = re.search(r"^#\s+(.+)$", md, re.M)
        name = name.group(1).strip() if name else d.name
        backend = re.search(r"^\*\*Backend:\*\*\s*(.+?)\s*$", md, re.M)
        vram = re.search(r"^\*\*VRAM:\*\*\s*(.+?)\s*$", md, re.M)
        rig_target = ""
        for label in ("the Arc B70 box", "the RTX PRO 5000 box", "the M4 Max laptop", "the L40S box"):
            if label.split()[-2].lower() in d.name:
                rig_target = label
        rig = {
            "slug": d.name,
            "name": name,
            "backend": backend.group(1).strip() if backend else "",
            "vram": vram.group(1).strip() if vram else "",
            "target": rig_target,
            "readme": md,
            "prs": _rig_prs(md),
            "gateway": _rig_gateway(md),
            "macros": _rig_macros(md),
        }
        rigs.append(rig)
        for f in sorted((d / "models").glob("*.md")):
            entries.append(parse_entry(f, d.name, rig))

    for e in entries:
        e["features"] = [name for name, fn in FEATURES if fn(e)]
        e["size"] = size_class(e["params_b"])
        e["ctx_class"] = ctx_class(e["context"])
        e["tags"] = e["features"] + [e["engine_family"], e["quant_family"], e["size"], e["ctx_class"]]
    rigs.sort(key=lambda r: RIG_ORDER.index(r["slug"]) if r["slug"] in RIG_ORDER else 99)
    entries.sort(key=lambda e: (RIG_ORDER.index(e["rig"]) if e["rig"] in RIG_ORDER else 99, e["slug"]))
    return {"rigs": rigs, "entries": entries}


def size_class(b: float | None) -> str:
    if b is None:
        return "size-unknown"
    if b <= 9:
        return "size-small"
    if b <= 30:
        return "size-mid"
    if b <= 70:
        return "size-large"
    return "size-xl"


def ctx_class(c: int | None) -> str:
    if not c:
        return "ctx-unknown"
    if c <= 32768:
        return "ctx-short"
    if c <= 131072:
        return "ctx-long"
    return "ctx-huge"


def _rig_prs(md: str) -> list[dict]:
    out = []
    for m in re.finditer(r"`(ggml-org/llama\.cpp|mostlygeek/llama-swap)#(\d+)`\s*\((merged [\d-]+|open|closed)\)\s*-\s*(.+)", md):
        out.append({"repo": m.group(1), "number": int(m.group(2)),
                    "state": m.group(3), "summary": m.group(4).strip()})
    for m in re.finditer(r"\[#(\d+)\]\(https://github\.com/ggml-org/llama\.cpp/pull/\d+\)\s*\|\s*([^|]+)\|\s*(.+)", md):
        out.append({"repo": "ggml-org/llama.cpp", "number": int(m.group(1)),
                    "state": m.group(2).strip(), "summary": m.group(3).strip()})
    return out


def _rig_gateway(md: str) -> list[list[str]]:
    sec = re.search(r"## Global gateway settings.*?\n(.*?)(?=\n## |\Z)", md, re.S)
    return _table(sec.group(1)) if sec else []


def _rig_macros(md: str) -> list[list[str]]:
    sec = re.search(r"## Macros.*?\n(.*?)(?=\n## |\Z)", md, re.S)
    return _table(sec.group(1)) if sec else []


if __name__ == "__main__":
    data = load(Path(__file__).resolve().parents[1])
    print(json.dumps({"rigs": [{k: v for k, v in r.items() if k != "readme"} for r in data["rigs"]],
                      "entries": data["entries"][:2]}, indent=1)[:4000])
