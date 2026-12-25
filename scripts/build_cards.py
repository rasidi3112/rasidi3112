#!/usr/bin/env python3
"""Generate the self-hosted SVG assets used by the profile README.

Writes:
  assets/cards/<repo>.svg  one card per featured repository (live star count)
  assets/spaces/<key>.svg  one tile per live demo (static)
  assets/readout.svg       pills with totals measured from the public repos

Data comes from the GitHub REST API (users/<user>/repos). Set GITHUB_TOKEN to
avoid the anonymous rate limit. For offline runs, pass --from-json FILE with a
JSON list of repository objects in the same shape the API returns.

Standard library only, so the workflow needs no pip install.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.request
from collections import Counter
from html import escape
from pathlib import Path

USER = "rasidi3112"
ROOT = Path(__file__).resolve().parent.parent

# Featured repositories, in display order: (repo, tag).
FEATURED = [
    ("Quantum-Machine-Learning", "qml"),
    ("quantum-chaos-framework", "physics"),
    ("quantum-simulation", "physics"),
    ("Quantum-crypto", "security"),
    ("Q-Edge", "qml"),
    ("pondok-ai", "ai"),
    ("qmutate", "testing"),
    ("quantum-ai-lab", "qml"),
]

TAG = {  # tag -> (label, symbol, gradient from, gradient to)
    "qml": ("Quantum ML", "ψ", "#FFD21E", "#FF9D00"),
    "physics": ("Quantum Physics", "ℏ", "#A5B4FC", "#6366F1"),
    "security": ("Post-Quantum Crypto", "⚿", "#F9A8D4", "#EC4899"),
    "ai": ("AI Systems", "∇", "#6EE7B7", "#10B981"),
    "testing": ("Quantum Testing", "✓", "#FCD34D", "#F59E0B"),
}

# Live demos: (title, emoji, runtime, file key, from, to). When
# assets/spaces/bg/<key>.jpg exists (a capture of the demo itself) it becomes
# the tile background; the emoji and gradient are the fallback.
SPACES = [
    ("Quantum Circuit Simulator", "⚛️", "Streamlit", "circuit-sim", "#F97316", "#EC4899"),
    ("Black Hole × Quantum Chaos", "🕳️", "WebGL", "black-hole", "#1E293B", "#7C3AED"),
    ("Mars 2100", "🪐", "Three.js", "mars-2100", "#EA580C", "#B91C1C"),
    ("Quantum Simulation", "🌊", "3D render", "quantum-sim", "#06B6D4", "#6366F1"),
    ("Learn AI", "🧠", "Static site", "learn-ai", "#10B981", "#0EA5E9"),
    ("Quantum Computing 3D", "🧊", "Three.js", "quantum-computing-3d", "#FACC15", "#F97316"),
]

LANG_COLOR = {
    "Python": "#3572A5", "TypeScript": "#3178C6", "JavaScript": "#F1E05A",
    "Jupyter Notebook": "#DA5B0B", "Dart": "#00B4AB", "HTML": "#E34C26",
}

MONO = 'ui-monospace,SFMono-Regular,Menlo,Consolas,&quot;DejaVu Sans Mono&quot;,monospace'
SANS = '-apple-system,BlinkMacSystemFont,&quot;Segoe UI&quot;,Inter,Helvetica,Arial,&quot;DejaVu Sans&quot;,sans-serif'


def fetch_repos(token: str | None) -> list[dict]:
    repos, page = [], 1
    while True:
        url = f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}&type=owner"
        req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                                   "User-Agent": "profile-readme-builder"})
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(req, timeout=30) as r:
            batch = json.load(r)
        repos += batch
        if len(batch) < 100:
            return repos
        page += 1


def fmt(n: int) -> str:
    return f"{n/1000:.1f}k" if n >= 1000 else str(n)


# Motion shared by every generated SVG. GitHub strips scripts, so everything
# is plain CSS: an entrance when the image loads, then a slow loop. Each asset
# gets a stagger index so a grid animates as a wave. Reduced-motion users get
# the static image.
def motion(i: int) -> str:
    d = .12 * i
    return f"""
    .rise{{opacity:0;transform-box:view-box;animation:rise .8s {d:.2f}s cubic-bezier(.2,.8,.2,1) forwards}}
    @keyframes rise{{from{{opacity:0;transform:translateY(10px) scale(.985)}}to{{opacity:1;transform:none}}}}
    .pop{{transform-box:fill-box;transform-origin:center;transform:scale(.4);animation:pop .7s {d + .25:.2f}s cubic-bezier(.3,1.6,.5,1) forwards}}
    @keyframes pop{{to{{transform:scale(1)}}}}
    .sheen{{transform:translateX(-160px);animation:sheen 7s {1.4 + d * 1.6:.2f}s cubic-bezier(.4,0,.2,1) infinite}}
    @keyframes sheen{{0%{{transform:translateX(-160px)}}22%,100%{{transform:translateX(560px)}}}}
    @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.rise{{opacity:1}}.pop{{transform:none}}.sheen{{display:none}}}}"""


def card(repo: dict, tag: str, i: int = 0) -> str:
    label, sym, c0, c1 = TAG[tag]
    name = escape(repo["name"])
    lang = repo.get("language") or ""
    lcol = LANG_COLOR.get(lang, "#9CA3AF")
    stars = fmt(repo.get("stargazers_count", 0))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="440" height="88" viewBox="0 0 440 88" role="img" aria-label="{name}, {label}, {lang}, {stars} stars">
  <title>{name}</title>
  <defs>
    <linearGradient id="accent" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c0}"/><stop offset="1" stop-color="{c1}"/></linearGradient>
    <linearGradient id="light" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{c0}" stop-opacity="0"/><stop offset=".5" stop-color="{c0}" stop-opacity=".16"/><stop offset="1" stop-color="{c0}" stop-opacity="0"/></linearGradient>
    <clipPath id="clip"><rect x="1" y="1" width="438" height="86" rx="14"/></clipPath>
  </defs>
  <style>
    .o{{font:15px {SANS};fill:#9CA3AF}}
    .n{{font:600 15px {SANS};fill:#111827}}
    .m{{font:13px {SANS};fill:#6B7280}}
    .s{{font:700 20px {SANS};fill:#fff}}{motion(i)}
  </style>
  <g class="rise">
    <rect x="1" y="1" width="438" height="86" rx="14" fill="#fff" stroke="#E5E7EB" stroke-width="1.5"/>
    <g clip-path="url(#clip)"><g transform="skewX(-20)"><rect class="sheen" x="0" y="-20" width="120" height="130" fill="url(#light)"/></g></g>
    <g class="pop">
      <rect x="18" y="20" width="48" height="48" rx="12" fill="url(#accent)"/>
      <text x="42" y="45" class="s" text-anchor="middle" dominant-baseline="central">{sym}</text>
    </g>
    <text x="82" y="38" class="o">rasidi3112/<tspan class="n">{name}</tspan></text>
    <text x="82" y="64" class="m">{escape(label)}  ·  <tspan fill="{lcol}">●</tspan> {escape(lang)}  ·  ☆ {stars}</text>
  </g>
</svg>
'''


# Ken Burns drift per tile: (scale, dx, dy) at the far end of the loop.
DRIFT = [(1.10, -10, -4), (1.12, 8, -6), (1.10, -6, 6), (1.12, 10, 4), (1.08, -8, -6), (1.10, 6, 6)]


def space(title: str, emoji: str, runtime: str, key: str, c0: str, c1: str, i: int = 0) -> str:
    bg = ROOT / "assets" / "spaces" / "bg" / f"{key}.jpg"
    sc, dx, dy = DRIFT[i % len(DRIFT)]
    if bg.exists():
        data = base64.b64encode(bg.read_bytes()).decode()
        art = (f'<g clip-path="url(#clip)"><image class="kb" href="data:image/jpeg;base64,{data}" width="290" height="150" '
               f'preserveAspectRatio="xMidYMid slice"/></g>'
               f'<rect width="290" height="150" rx="16" fill="url(#shade)"/>')
    else:
        art = (f'<rect width="290" height="150" rx="16" fill="url(#bg)"/>'
               f'<text x="145" y="72" class="e" text-anchor="middle" dominant-baseline="central">{emoji}</text>')
    d = .12 * i
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="290" height="150" viewBox="0 0 290 150" role="img" aria-label="{escape(title)} live demo">
  <title>{escape(title)}</title>
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c0}"/><stop offset="1" stop-color="{c1}"/></linearGradient>
    <linearGradient id="shade" x1="0" y1="0" x2="0" y2="1"><stop offset=".45" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".72"/></linearGradient>
    <linearGradient id="light" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".14"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
    <clipPath id="clip"><rect width="290" height="150" rx="16"/></clipPath>
  </defs>
  <style>
    .t{{font:700 17px {SANS};fill:#fff}}
    .r{{font:600 11px {SANS};fill:#fff}}
    .e{{font:34px {SANS}}}
    .kb{{transform-box:fill-box;transform-origin:center;animation:kb 16s {d:.2f}s ease-in-out infinite alternate}}
    @keyframes kb{{from{{transform:scale(1.02)}}to{{transform:translate({dx}px,{dy}px) scale({sc})}}}}
    .title{{opacity:0;animation:rise .8s {d + .35:.2f}s cubic-bezier(.2,.8,.2,1) forwards}}{motion(i)}
  </style>
  <g class="rise">
    {art}
    <g clip-path="url(#clip)"><g transform="skewX(-20)"><rect class="sheen" x="0" y="-30" width="110" height="210" fill="url(#light)"/></g></g>
    <rect x="204" y="12" width="74" height="22" rx="11" fill="#000" fill-opacity=".35"/>
    <text x="241" y="27" class="r" text-anchor="middle">{escape(runtime)}</text>
    <text x="18" y="132" class="t title">{escape(title)}</text>
  </g>
</svg>
'''


def readout(repos: list[dict]) -> str:
    own = [r for r in repos if not r.get("fork") and r["name"].lower() != USER.lower()]
    stars = sum(r.get("stargazers_count", 0) for r in own)
    langs = Counter(r["language"] for r in own if r.get("language"))
    pills = [f"☆ {fmt(stars)} stars", f"{len(own)} original repos"] + [l for l, _ in langs.most_common(3)]
    x, body = 0, ""
    for k, p in enumerate(pills):
        w = 22 + 8.2 * len(p)
        body += (f'<g class="pill" style="animation-delay:{.4 + .1 * k:.1f}s">'
                 f'<rect x="{x + 1}" y="1" width="{w:.0f}" height="34" rx="17" fill="#fff" stroke="#E5E7EB" stroke-width="1.5"/>'
                 f'<text x="{x + 1 + w / 2:.0f}" y="23" class="p" text-anchor="middle">{escape(p)}</text></g>')
        x += w + 10
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{x:.0f}" height="36" viewBox="0 0 {x:.0f} 36" role="img" aria-label="{stars} stars across {len(own)} original public repositories">
  <style>
    .p{{font:500 14px {SANS};fill:#374151}}
    .pill{{opacity:0;animation:in .6s cubic-bezier(.2,.8,.2,1) forwards}}
    @keyframes in{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}
    @media (prefers-reduced-motion:reduce){{.pill{{animation:none;opacity:1}}}}
  </style>
  {body}
</svg>
'''


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-json", type=Path)
    args = ap.parse_args()
    repos = (json.loads(args.from_json.read_text()) if args.from_json
             else fetch_repos(os.environ.get("GITHUB_TOKEN")))
    by_name = {r["name"]: r for r in repos}

    out = ROOT / "assets" / "cards"
    out.mkdir(parents=True, exist_ok=True)
    for i, (name, tag) in enumerate(FEATURED):
        repo = by_name.get(name)
        if repo is None:
            print(f"warning: {name} not found, card left as is", file=sys.stderr)
            continue
        (out / f"{name}.svg").write_text(card(repo, tag, i), encoding="utf-8")
    spaces = ROOT / "assets" / "spaces"
    spaces.mkdir(parents=True, exist_ok=True)
    for i, (title, emoji, runtime, key, c0, c1) in enumerate(SPACES):
        (spaces / f"{key}.svg").write_text(space(title, emoji, runtime, key, c0, c1, i), encoding="utf-8")
    (ROOT / "assets" / "readout.svg").write_text(readout(repos), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
