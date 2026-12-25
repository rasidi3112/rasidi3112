#!/usr/bin/env python3
"""Draw assets/header.svg: a two-qubit circuit being trained on its own energy landscape.

Circuit:      RY(a) on qubit 1, RY(b) on qubit 2, then CNOT, starting from |00>.
Hamiltonian:  H = -Z1 Z2 - X1 - X2, the two-site transverse-field Ising model.
Energy:       E(a, b) = -cos b - sin b (1 + sin a). Its minimum is -sqrt(5), the exact ground
              state energy, at a = pi/2, b = atan 2.
The amber path is plain gradient descent with parameter-shift gradients. The two small Bloch
spheres show each qubit after its RY gate, at the parameters of the moment.
Standard library only. The header is static, so run this by hand after a change:
    python scripts/build_header.py
"""
from __future__ import annotations

import math
import re
from pathlib import Path

from project_cards import AMBER, GREY, INK, LINE, SANS, anim, cam, el, line, mix, n, o, rot

pi, sin, cos = math.pi, math.sin, math.cos
START, RATE, STEPS = (.45, -1.75), .24, 48
DUR, FRAMES, SWAY = 16, 96, 32          # seconds, keyframes of the ball, keyframes of the surface
RUN = (.06, .70)                        # part of the loop in which the descent happens


def energy(a, b):
    return -cos(b) - sin(b) * (1 + sin(a))


def descent():
    p = [START]
    for _ in range(STEPS):
        a, b = p[-1]
        ga = (energy(a + pi / 2, b) - energy(a - pi / 2, b)) / 2        # parameter-shift rule, exact for RY
        gb = (energy(a, b + pi / 2) - energy(a, b - pi / 2)) / 2
        p.append((a - RATE * ga, b - RATE * gb))
    return p


def surface(run=RUN):
    A0, A1, B0, B1 = pi / 2 - pi, pi / 2 + pi, -2.6, 2.1
    LOW = -2.9
    def view(a, b, e, t):
        x, z = (a - pi / 2) / pi * 1.62, ((b - B0) / (B1 - B0) * 2 - 1) * 1.12
        q = rot((x, e * .24, z), 0, 2, -.36 + .09 * sin(t * 2 * pi))
        sx, sy, _ = cam(q, .66, 8, 107)
        return sx, sy
    out, R, M = [], 27, 40
    for r in range(R):
        b = B0 + (B1 - B0) * r / (R - 1)
        ds = []
        for f in range(SWAY + 1):
            t = f / SWAY
            top = [view(A0 + (A1 - A0) * m / M, b, energy(A0 + (A1 - A0) * m / M, b), t) for m in range(M + 1)]
            ds.append(line([view(A0, b, LOW, t)] + top + [view(A1, b, LOW, t)], True))
        out.append(el("path", f'fill="#fff" stroke="{mix(LINE, INK, .10 + .62 * r / (R - 1))}" stroke-width="1.1"', DUR, d=ds))
    P = descent()
    prog = [min(1, max(0, (f / FRAMES - run[0]) / (run[1] - run[0]))) for f in range(FRAMES + 1)]
    def at(u):
        u *= STEPS
        i = min(STEPS - 1, int(u))
        return tuple(x + (y - x) * (u - i) for x, y in zip(P[i], P[i + 1]))
    now = [at(u) for u in prog]
    spot = lambda p, t: view(*p, energy(*p), t)
    trail = [[spot(p, f / SWAY) for p in P] for f in range(SWAY + 1)]
    frac = []                           # drawn share of the trail, measured on the middle view
    L = [0]
    for u, v in zip(trail[0], trail[0][1:]):
        L.append(L[-1] + math.dist(u, v))
    for u in prog:
        i = min(STEPS - 1, int(u * STEPS))
        frac.append((L[i] + (L[i + 1] - L[i]) * (u * STEPS - i)) / L[-1])
    fade = [o(min(1, (1 - f / FRAMES) / .05, .001 + f / FRAMES / .03)) for f in range(FRAMES + 1)]
    ball = [spot(p, f / FRAMES) for f, p in enumerate(now)]
    out.append(f'<g>{anim("opacity", fade, DUR)}'
               + el("path", f'stroke="{AMBER}" stroke-width="3" pathLength="1" stroke-dasharray="1 2"', DUR, d=[line(q) for q in trail],
                    stroke_dashoffset=[f"{1 - v:.3f}" for v in frac])
               + el("circle", f'r="7" fill="{AMBER}" stroke="#fff" stroke-width="2"', DUR, cx=[n(q[0]) for q in ball], cy=[n(q[1]) for q in ball]) + "</g>")
    def label(text, a, b, e, dx, dy):
        q = [view(a, b, e, f / SWAY) for f in range(SWAY + 1)]
        return el("text", f'font-size="17" fill="{GREY}" text-anchor="middle"', DUR, body=text, x=[n(u + dx) for u, _ in q], y=[n(v + dy) for _, v in q])
    out.append(label("θ₁", pi / 2, B1, LOW, 0, -12) + label("θ₂", A0, (B0 + B1) / 2, LOW, -24, 0))
    return "".join(out), now


def bloch(x, y, angles):
    """Bloch sphere seen from the front: |0> is up and RY(t) turns the arrow by t in this plane."""
    r = 23
    tip = [(r * sin(t), -r * cos(t)) for t in angles]
    return (f'<g transform="translate({x} {y})"><circle r="{r}" fill="#fff" stroke="{INK}" stroke-width="1.4"/>'
            f'<ellipse rx="{r}" ry="7" stroke="{LINE}" stroke-width="1.2"/><path d="M0 -{r}V{r}" stroke="{LINE}" stroke-width="1.2"/>'
            + el("path", f'stroke="{AMBER}" stroke-width="2.6"', DUR, d=[f"M0 0L{n(u)} {n(v)}" for u, v in tip])
            + el("circle", f'r="4" fill="{AMBER}"', DUR, cx=[n(u) for u, _ in tip], cy=[n(v) for _, v in tip]) + "</g>")


def header() -> str:
    surf, now = surface()
    end, at_end = surface((-2, -1))                 # finished run, shown when the reader prefers no motion
    end = re.sub(r"<animate [^>]*/>", "", end)
    y1, y2 = 206, 266
    ry = lambda y, k: (f'<rect x="112" y="{y - 19}" width="76" height="38" rx="7" fill="#fff" stroke="{INK}" stroke-width="1.4"/>'
                       f'<text x="150" y="{y + 5.5}" text-anchor="middle" font-size="16" fill="{INK}">R<tspan font-size="11.5" dy="3">Y</tspan><tspan dy="-3">(θ</tspan><tspan font-size="11.5" dy="3">{k}</tspan><tspan dy="-3">)</tspan></text>')
    meter = lambda y: (f'<rect x="392" y="{y - 19}" width="44" height="38" rx="7" fill="#fff" stroke="{INK}" stroke-width="1.4"/>'
                       f'<path d="M402 {y + 9}a12 12 0 0 1 24 0M414 {y + 9}l8 -15" stroke="{INK}" stroke-width="1.4"/>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="340" viewBox="0 0 1200 340" fill="none" role="img" aria-labelledby="t d">
<title id="t">Ahmad Rasidi</title>
<desc id="d">Quantum computing and AI. A two-qubit circuit is trained by gradient descent: its parameters move down the energy surface of the two-site transverse-field Ising model until they reach the ground state.</desc>
<style>text{{font-family:{SANS}}}.still{{display:none}}@media (prefers-reduced-motion:reduce){{.move{{display:none}}.still{{display:inline}}}}</style>
<rect x=".75" y=".75" width="1198.5" height="338.5" rx="20" fill="#fff" stroke="#E5E7EB" stroke-width="1.5"/>
<text x="58" y="98" font-size="58" font-weight="800" fill="{INK}" letter-spacing="-.5">Ahmad Rasidi</text>
<text x="61" y="134" font-size="21" fill="#4B5563">Quantum computing and AI</text>
<g stroke-linecap="round" stroke-linejoin="round">
<path d="M92 {y1}H392M92 {y2}H392" stroke="#9CA3AF" stroke-width="1.5"/>
<path d="M436 {y1 - 2}H470M436 {y1 + 2}H470M436 {y2 - 2}H470M436 {y2 + 2}H470" stroke="#9CA3AF" stroke-width="1.2"/>
<text x="84" y="{y1 + 5.5}" text-anchor="end" font-size="16" fill="{GREY}">|0⟩</text><text x="84" y="{y2 + 5.5}" text-anchor="end" font-size="16" fill="{GREY}">|0⟩</text>
{ry(y1, 1)}{ry(y2, 2)}
<g class="move">{bloch(248, y1, [p[0] for p in now])}{bloch(248, y2, [p[1] for p in now])}</g><g class="still">{bloch(248, y1, [at_end[0][0]] * 2)}{bloch(248, y2, [at_end[0][1]] * 2)}</g>
<path d="M332 {y1}V{y2 + 12}M320 {y2}H344" stroke="{INK}" stroke-width="1.6"/><circle cx="332" cy="{y1}" r="5" fill="{INK}"/><circle cx="332" cy="{y2}" r="12" stroke="{INK}" stroke-width="1.6"/>
{meter(y1)}{meter(y2)}
<text x="480" y="{(y1 + y2) / 2 + 6}" font-size="17" fill="{INK}">E(θ)</text>
<path d="M498 {(y1 + y2) / 2 + 20}V312H150V294M145 300L150 293L155 300" stroke="{AMBER}" stroke-width="1.6"/>
<rect x="246" y="300" width="146" height="24" fill="#fff"/><text x="319" y="317.5" text-anchor="middle" font-size="16" fill="{INK}">θ ← θ − η ∇E(θ)</text>
<g transform="translate(872 134)"><g class="move">{surf}</g><g class="still">{end}</g></g>
</g>
</svg>
'''
    return svg


if __name__ == "__main__":
    (Path(__file__).resolve().parent.parent / "assets" / "header.svg").write_text(header(), encoding="utf-8")
