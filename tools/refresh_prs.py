#!/usr/bin/env python3
"""Snapshot the upstream PRs authored by anantshri into site/data/prs.json.

The site never calls the GitHub API at build time: builds stay offline and
reproducible, and the snapshot is reviewed as a normal file diff.

    python3 tools/refresh_prs.py

Requires GITHUB_TOKEN (or an authenticated `gh`).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

AUTHOR = "anantshri"
REPOS = ["ggml-org/llama.cpp", "mostlygeek/llama-swap"]
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site" / "data" / "prs.json"


def token() -> str:
    t = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if t:
        return t.strip()
    try:
        return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        sys.exit("no GITHUB_TOKEN and no authenticated gh")


def api(url: str, tok: str) -> dict:
    req = urllib.request.Request(url, headers={
        "Authorization": f"token {tok}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "llm-playbooks-refresh",
    })
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def main() -> None:
    tok = token()
    prs = []
    for repo in REPOS:
        q = f"author:{AUTHOR}+repo:{repo}+is:pr"
        found = api(f"https://api.github.com/search/issues?q={q}&per_page=100", tok)
        for it in found["items"]:
            d = api(f"https://api.github.com/repos/{repo}/pulls/{it['number']}", tok)
            prs.append({
                "repo": repo,
                "number": d["number"],
                "title": d["title"],
                "url": d["html_url"],
                "state": d["state"],
                "merged": bool(d.get("merged_at")),
                "merged_at": d.get("merged_at"),
                "created_at": d["created_at"],
                "additions": d.get("additions"),
                "deletions": d.get("deletions"),
                "changed_files": d.get("changed_files"),
                "labels": [l["name"] for l in d.get("labels", [])],
            })
            print(f"  {repo}#{d['number']} {d['state']}{' merged' if d.get('merged_at') else ''}", flush=True)
    prs.sort(key=lambda p: (p["repo"], -p["number"]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(prs, indent=1) + "\n")
    print(f"wrote {len(prs)} PRs to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
