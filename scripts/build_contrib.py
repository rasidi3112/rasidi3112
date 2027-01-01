#!/usr/bin/env python3
"""Rebuild the "Open-source contributions" grid in README.md.

Finds every pull request rasidi3112 opened in repositories owned by other
organisations, keeps the merged ones, groups them by organisation and writes a
logo grid between the CONTRIB markers in README.md. Pull requests still in
review are not shown; once the first one in an organisation (say, NASA) is
merged, it takes its place in the grid on the next run.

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
    "nasa", "nasa-ammos", "openai", "anthropics", "microsoft", "google", "nvidia", "google-deepmind", "deepmind",
    "apple", "meta", "facebook", "facebookresearch", "pytorch", "tensorflow", "aws", "amazon-braket",
    "awslabs", "ibm", "qiskit", "kubernetes", "google-gemini", "flutter", "keras-team", "googlechrome", "angular",
    "huggingface",
    "aws-amplify", "mui", "vercel", "nodejs", "rust-lang", "golang", "python", "numpy", "scipy",
]

# Organisations left out on purpose (e.g. awesome-lists, where a PR only adds a link).
SKIP = {"hashgraph-online"}

# Display names where the organisation's own name is long or missing.
NAMES = {
    "microsoft": "Microsoft", "google": "Google", "nvidia": "NVIDIA", "google-deepmind": "DeepMind",
    "amazon-braket": "Amazon Braket", "kubernetes": "Kubernetes", "google-gemini": "Google Gemini",
    "flutter": "Flutter", "keras-team": "Keras", "aws-amplify": "AWS Amplify", "mui": "MUI",
    "ant-design": "Ant Design", "open-webui": "Open WebUI", "logseq": "Logseq",
    "infiniflow": "RAGFlow", "langgenius": "Dify", "apple": "Apple", "angular": "Angular",
    "googlechrome": "Google Chrome", "hashgraph-online": "Hashgraph Online", "nasa": "NASA", "nasa-ammos": "NASA AMMOS",
    "puppeteer": "Puppeteer", "aws-powertools": "Powertools for AWS",
    "aws-cloudformation": "AWS CloudFormation", "tensorcircuit": "TensorCircuit",
}

# Product label per repository. The grid shows the label of the repository
# with the merged PRs, never of one whose PRs are still in review.
REPO_AREAS = {
    "microsoft/qdk": "Quantum Dev Kit", "nvidia/cudaq-pulse": "CUDA-Q Pulse",
    "google-deepmind/mujoco": "MuJoCo", "kubernetes/website": "Website",
    "google-gemini/cookbook": "Cookbook", "flutter/website": "Website",
    "keras-team/keras-io": "keras.io", "aws-amplify/amplify-ui": "Amplify UI",
    "mui/mui-x": "MUI X", "amazon-braket/amazon-braket-examples": "Braket Examples",
    "amazon-braket/amazon-braket-default-simulator-python": "Braket Simulator",
    "amazon-braket/amazon-braket-algorithm-library": "Algorithm Library",
    "nvidia/cuda-quantum": "CUDA-Q", "nasa/cea": "CEA", "apple/pkl": "Pkl",
    "google/go-cloud": "Go Cloud", "microsoft/data-formulator": "Data Formulator",
    "microsoft/rushstack": "Rush Stack", "googlechrome/lighthouse": "Lighthouse",
    "angular/angular": "Framework",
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
    """One entry per organisation with a merged PR, best known first."""
    orgs: dict[str, dict] = {}
    for it in items:
        repo = it["repository_url"].split("/repos/")[1]
        owner = repo.split("/")[0]
        merged = bool((it.get("pull_request") or {}).get("merged_at"))
        if not merged:
            continue  # in review or closed without merge: not shown
        meta = repo_meta(repo)
        if owner.lower() in SKIP:
            continue
        if meta["owner_type"] != "Organization":
            continue  # personal accounts are not companies
        o = orgs.setdefault(owner.lower(), {"login": owner, "merged": 0, "stars": 0, "repos": {}})
        o["merged"] += 1
        o["stars"] = max(o["stars"], meta["stars"])
        r = o["repos"].setdefault(repo, [0, meta["stars"]])
        r[0] += 1

    def rank(o):
        k = o["login"].lower()
        return (PRIORITY.index(k) if k in PRIORITY else len(PRIORITY), -o["stars"], k)

    out = sorted(orgs.values(), key=rank)
    for o in out:
        k = o["login"].lower()
        o["name"] = NAMES.get(k, o["login"])
        o["area"] = area(shown_repo(o["repos"]))
    return out


def shown_repo(repos: dict[str, list[int]]) -> str:
    """The repository with the most merged PRs. Ties go to the bigger repository."""
    return max(repos, key=lambda r: repos[r])


def area(repo: str) -> str:
    """Product label for a repository; defaults to the repository's name."""
    return REPO_AREAS.get(repo.lower(), repo.split("/")[1])


def nb(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(" ", "&nbsp;")


def render(orgs: list[dict]) -> str:
    top, rest = orgs[:TOP], orgs[TOP:]
    cells = []
    for o in top:
        q = urllib.parse.quote(f"is:pr author:{USER} org:{o['login']}")
        url = f"https://github.com/search?q={q}&amp;type=pullrequests"
        cells.append(
            f'    <td align="center" width="{100 // COLS}%"><img src="assets/spacer.svg" width="112" height="1" alt=""/><br/>'
            f'<a href="{url}"><img src="https://github.com/{o["login"]}.png?size=96" width="44" height="44" alt="{o["name"]}"/><br/>'
            f'<b>{nb(o["name"])}</b></a><br/><sub>{nb(o["area"])}<br/>Merged</sub></td>')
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
    print("contributions:", ", ".join(f"{o['name']} ({o['merged']})" for o in orgs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
