#!/usr/bin/env python3
"""Rebuild the "Open-source contributions" grid in README.md.

Finds every pull request rasidi3112 opened in repositories owned by other
organisations, keeps the merged and still-open ones, groups them by
organisation and writes a logo grid between the CONTRIB markers in README.md.
A new organisation (say, NASA) appears on the next run with its GitHub logo.

Ordering: organisations in PRIORITY first, in that order; any other
organisation after them, by the star count of the repository contributed to.
The grid shows the top TOP organisations; the rest are named in one line.

Standard library only. Set GITHUB_TOKEN to avoid the anonymous rate limit.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

USER = "rasidi3112"
ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
START, END = "<!-- CONTRIB:START -->", "<!-- CONTRIB:END -->"
TOP, COLS = 10, 5

# Prestige order, best known first. Lower-case GitHub logins.
PRIORITY = [
    "nasa", "openai", "anthropics", "microsoft", "google", "nvidia", "google-deepmind", "deepmind",
    "apple", "meta", "facebook", "facebookresearch", "pytorch", "tensorflow", "aws", "amazon-braket",
    "awslabs", "ibm", "qiskit", "kubernetes", "google-gemini", "flutter", "keras-team", "huggingface",
    "aws-amplify", "mui", "vercel", "nodejs", "rust-lang", "golang", "python", "numpy", "scipy",
]

# Organisations left out on purpose (e.g. awesome-lists, where a PR only adds a link).
SKIP = {"hashgraph-online"}

# Display names where the organisation's own name is long or missing.
NAMES = {
    "microsoft": "Microsoft", "nvidia": "NVIDIA", "google-deepmind": "DeepMind",
    "amazon-braket": "Amazon Braket", "kubernetes": "Kubernetes", "google-gemini": "Google Gemini",
    "flutter": "Flutter", "keras-team": "Keras", "aws-amplify": "AWS Amplify", "mui": "MUI",
    "ant-design": "Ant Design", "open-webui": "Open WebUI", "logseq": "Logseq",
    "infiniflow": "RAGFlow", "langgenius": "Dify", "apple": "Apple", "angular": "Angular",
    "googlechrome": "Google Chrome", "hashgraph-online": "Hashgraph Online", "nasa": "NASA",
}

# Product label per repository. The grid shows the label of the repository
# whose PRs the status refers to, so "Merged" never sits under a product
# whose PRs are still in review.
REPO_AREAS = {
    "microsoft/qdk": "Quantum Dev Kit", "nvidia/cudaq-pulse": "CUDA-Q Pulse",
    "google-deepmind/mujoco": "MuJoCo", "kubernetes/website": "Website",
    "google-gemini/cookbook": "Cookbook", "flutter/website": "Website",
    "keras-team/keras-io": "keras.io", "aws-amplify/amplify-ui": "Amplify UI",
    "mui/mui-x": "MUI X", "amazon-braket/amazon-braket-examples": "Braket Examples",
    "amazon-braket/amazon-braket-default-simulator-python": "Braket Simulator",
    "amazon-braket/amazon-braket-algorithm-library": "Algorithm Library",
    "nvidia/cuda-quantum": "CUDA-Q", "nasa/cea": "CEA", "apple/pkl": "Pkl",
}


def api(path: str, token: str | None) -> dict:
    req = urllib.request.Request(f"https://api.github.com/{path}",
                                 headers={"Accept": "application/vnd.github+json",
                                          "User-Agent": "profile-readme-builder"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def search_prs(token: str | None) -> list[dict]:
    items, page = [], 1
    q = urllib.parse.quote(f"author:{USER} type:pr -user:{USER}")
    while True:
        data = api(f"search/issues?q={q}&per_page=100&page={page}", token)
        items += data["items"]
        if len(data["items"]) < 100 or page * 100 >= data["total_count"]:
            return items
        page += 1


def group(items: list[dict], repo_meta) -> list[dict]:
    """One entry per organisation: status, area, link and ranking key."""
    orgs: dict[str, dict] = {}
    for it in items:
        repo = it["repository_url"].split("/repos/")[1]
        owner = repo.split("/")[0]
        merged = bool((it.get("pull_request") or {}).get("merged_at"))
        if it["state"] == "closed" and not merged:
            continue  # closed without merge: not a contribution
        meta = repo_meta(repo)
        if owner.lower() in SKIP:
            continue
        if meta["owner_type"] != "Organization":
            continue  # personal accounts are not companies
        o = orgs.setdefault(owner.lower(), {"login": owner, "merged": 0, "open": 0, "stars": 0, "repos": {}})
        o["merged" if merged else "open"] += 1
        o["stars"] = max(o["stars"], meta["stars"])
        r = o["repos"].setdefault(repo, [0, 0, meta["stars"]])
        r[0 if merged else 1] += 1

    def rank(o):
        k = o["login"].lower()
        return (PRIORITY.index(k) if k in PRIORITY else len(PRIORITY), -o["stars"], k)

    out = sorted(orgs.values(), key=rank)
    for o in out:
        k = o["login"].lower()
        o["name"] = NAMES.get(k, o["login"])
        o["status"] = "Merged" if o["merged"] else "In review"
        o["area"] = area(shown_repo(o["repos"], o["merged"] > 0))
    return out


def shown_repo(repos: dict[str, list[int]], merged: bool) -> str:
    """The repository behind the status shown: where the merged PRs are if any
    merged, otherwise where the open PRs are. Ties go to the bigger repository."""
    i = 0 if merged else 1
    return max((r for r, c in repos.items() if c[i]), key=lambda r: (repos[r][i], repos[r][2]))


def area(repo: str) -> str:
    """Product label for a repository; defaults to the repository's name."""
    return REPO_AREAS.get(repo.lower(), repo.split("/")[1])


def nb(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(" ", "&nbsp;")


def render(orgs: list[dict]) -> str:
    top, rest = orgs[:TOP], [o for o in orgs[TOP:] if o["merged"]]
    cells = []
    for o in top:
        q = urllib.parse.quote(f"is:pr author:{USER} org:{o['login']}")
        url = f"https://github.com/search?q={q}&amp;type=pullrequests"
        cells.append(
            f'    <td align="center" width="{100 // COLS}%"><img src="assets/spacer.svg" width="112" height="1" alt=""/><br/>'
            f'<a href="{url}"><img src="https://github.com/{o["login"]}.png?size=96" width="44" height="44" alt="{o["name"]}"/><br/>'
            f'<b>{nb(o["name"])}</b></a><br/><sub>{nb(o["area"])}<br/>{o["status"]}</sub></td>')
    rows = "\n".join("  <tr>\n" + "\n".join(cells[i:i + COLS]) + "\n  </tr>" for i in range(0, len(cells), COLS))
    all_url = (f"https://github.com/search?q={urllib.parse.quote(f'author:{USER} is:pr is:merged')}"
               "&amp;type=pullrequests")
    also = ""
    if rest:
        names = [o["name"] for o in rest]
        listed = ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0]
        also = f"Also merged in {listed} · "
    return (f'{START}\n<table width="100%">\n{rows}\n</table>\n\n'
            f'<sub>{also}<a href="{all_url}">all merged PRs →</a></sub>\n{END}')


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN")
    if len(sys.argv) == 3:  # offline: search items JSON + {repo: {owner_type, stars}} JSON
        items = json.loads(Path(sys.argv[1]).read_text())
        meta = json.loads(Path(sys.argv[2]).read_text())
        repo_meta = lambda r: meta.get(r, {"owner_type": "Organization", "stars": 0})
    else:
        items = search_prs(token)
        cache: dict[str, dict] = {}

        def repo_meta(r: str) -> dict:
            if r not in cache:
                d = api(f"repos/{r}", token)
                cache[r] = {"owner_type": d["owner"]["type"], "stars": d["stargazers_count"]}
            return cache[r]

    orgs = group(items, repo_meta)
    if not orgs:
        print("no contributions found; README left as is", file=sys.stderr)
        return 0
    text = README.read_text(encoding="utf-8")
    if START not in text or END not in text:
        print("CONTRIB markers missing in README.md", file=sys.stderr)
        return 1
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: render(orgs), text, flags=re.S)
    README.write_text(new, encoding="utf-8")
    print("contributions:", ", ".join(f"{o['name']} ({o['status']})" for o in orgs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
