"""Project cards with small animated 3D and 4D line drawings (standard library only).

The look follows assets/header.svg: white card, grey hairlines, dark ink, one amber
accent. In every drawing the accent marks the one thing the project is about.
All shapes are computed, rotated in 3D or 4D, projected and written as SVG keyframes.

scripts/build_cards.py writes one card for every entry of CARDS. To feature another
repository, add an entry there and link the image in README.md.
"""
from __future__ import annotations

import cmath
import math
import re
from html import escape
from itertools import combinations, product

SANS = '-apple-system,BlinkMacSystemFont,&quot;Segoe UI&quot;,Inter,Helvetica,Arial,&quot;DejaVu Sans&quot;,sans-serif'
INK, GREY, LINE, AMBER, PALE = "#111827", "#6B7280", "#D5D9E2", "#FF9D00", "#FFF1CC"
W, H = 440, 176
CX, CY = 342, 88                 # centre of the drawing, which stays inside a radius of about 74
TAU = 2 * math.pi
sin, cos = math.sin, math.cos


# ---- helpers -------------------------------------------------------------

def n(v: float) -> str:
    s = f"{v:.1f}"
    s = s[:-2] if s.endswith(".0") else s
    return "0" if s == "-0" else s


def o(v: float, d: int = 2) -> str:
    return f"{max(0, min(1, v)):.{d}f}".lstrip("0").rstrip("0").rstrip(".") or "0"


def anim(attr: str, vals: list[str], dur: float, extra: str = "") -> str:
    if len(set(vals)) == 1:
        return ""
    return f'<animate attributeName="{attr}" dur="{dur:g}s" repeatCount="indefinite" values="{";".join(vals)}"{extra}/>'


def el(tag: str, fixed: str, dur: float, body: str = "", **attrs: list[str]) -> str:
    """An element whose attributes run through keyframes; frame 0 is the still image."""
    a = "".join(f' {k.replace("_", "-")}="{v[0]}"' for k, v in attrs.items())
    kids = "".join(anim(k.replace("_", "-"), v, dur) for k, v in attrs.items()) + body
    return f"<{tag}{' ' + fixed if fixed else ''}{a}" + (f">{kids}</{tag}>" if kids else "/>")


def rot(p, a, b, t):
    q = list(p)
    q[a], q[b] = p[a] * cos(t) - p[b] * sin(t), p[a] * sin(t) + p[b] * cos(t)
    return q


def cam(p, tilt, d, s):
    """Tilt towards the viewer, then perspective. y is up. Returns x, y, depth (larger is nearer)."""
    x, y, z = p
    y, z = y * cos(tilt) - z * sin(tilt), y * sin(tilt) + z * cos(tilt)
    k = d / (d - z)
    return x * k * s, -y * k * s, z


def mix(a: str, b: str, t: float) -> str:
    t = max(0, min(1, t))
    ca, cb = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (a, b))
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ca, cb))


def line(pts, close=False):
    """Path through the points; relative steps between rounded points keep the files small."""
    p = [(round(x * 10), round(y * 10)) for x, y in pts]
    f = lambda v: re.sub(r"^(-?)0\.", r"\1.", n(v / 10))
    d = f"M{f(p[0][0])} {f(p[0][1])}l"
    for (a, b), (x, y) in zip(p, p[1:]):
        u, v = f(x - a), f(y - b)
        d += ("" if d[-1] == "l" or u[0] == "-" else " ") + u + ("" if v[0] == "-" else " ") + v
    return d + ("z" if close else "")


def dots(S, **kw):
    return dict(cx=[n(s[0]) for s in S], cy=[n(s[1]) for s in S], **kw)


# ---- drawings, each around (0, 0) -----------------------------------------

def tesseract():
    """4-cube. Its 16 corners are the basis states of 4 qubits and an edge flips one qubit; the
    edges of the fourth axis are amber. Half a turn in two planes maps every axis onto itself."""
    N, dur = 60, 20
    V = list(product((-1, 1), repeat=4))
    E = [(a, b) for a, b in combinations(range(16), 2) if sum(x != y for x, y in zip(V[a], V[b])) == 1]
    fr = []
    for f in range(N + 1):
        t, P = f / N * math.pi + .35, []
        for v in V:
            q = rot(rot(v, 0, 3, t), 1, 2, t)
            k = 2.9 / (2.9 - q[3])
            sx, sy, _ = cam(rot([c * k for c in q[:3]], 0, 2, .5), .38, 9, 25)
            P.append((sx, sy, (q[3] + 1.42) / 2.84))
        fr.append(P)
    out = []
    for fourth in (False, True):
        for a, b in E:
            if (V[a][3] != V[b][3]) == fourth:
                w = [(P[a][2] + P[b][2]) / 2 for P in fr]
                out.append(el("path", f'stroke="{AMBER if fourth else INK}"', dur, d=[line([P[a][:2], P[b][:2]]) for P in fr],
                              stroke_opacity=[o((.45 if fourth else .16) + .7 * x) for x in w]))
    for i in range(16):
        out.append(el("circle", f'fill="{INK}"', dur, **dots([P[i] for P in fr], r=[n(1.2 + 1.5 * P[i][2]) for P in fr])))
    return "".join(out)


# The 12 strongest couplings of SYKHamiltonian(8, seed=1) in quantum-chaos-framework.
SYK = ((0, 2, 6, 7), (0, 3, 4, 5), (1, 2, 3, 6), (0, 4, 6, 7), (3, 5, 6, 7), (0, 2, 5, 6),
       (1, 2, 4, 6), (0, 3, 6, 7), (2, 3, 5, 6), (0, 1, 2, 6), (2, 4, 6, 7), (0, 4, 5, 6))


def syk():
    """SYK model with 8 Majorana modes: every coupling joins four modes, here one amber tetrahedron
    at a time. The modes sit on the corners of a 16-cell in 4D. SYK has no geometry of its own, so
    that placement is a free choice. A quarter turn maps the 16-cell onto itself."""
    Q, dur = 15, 36
    V = [[(1, -1)[i % 2] if m == i // 2 else 0 for m in range(4)] for i in range(8)]
    def view(v, f):
        t = f / (4 * Q) * TAU
        q = rot(rot(v, 0, 3, t), 1, 2, t)
        q = rot(rot(q, 0, 1, .55), 2, 3, .45)
        k = 2.6 / (2.6 - q[3])
        sx, sy, _ = cam(rot([c * k for c in q[:3]], 0, 2, .4), .35, 9, 58)
        return sx, sy + 6, (q[3] + 1) / 2
    fr = [[view(v, f) for v in V] for f in range(4 * Q + 1)]
    out = []
    for a, b in combinations(range(8), 2):
        S = [(P[a], P[b]) for P in fr[:Q + 1]]
        out.append(el("path", f'stroke="{INK}"', dur / 4, d=[line([p[:2], q[:2]]) for p, q in S],
                      stroke_opacity=[o(.10 + .35 * (p[2] + q[2]) / 2) for p, q in S]))
    slot = 4 * Q // len(SYK)
    for i, q in enumerate(SYK):
        m = slot + 1                                        # one frame of cross-fade
        fs = [i * slot + k for k in range(m + 1)]
        begin = 0
        P = [[fr[f % (4 * Q)][v][:2] for v in q] for f in fs]
        if fs[-1] > 4 * Q:                                  # runs over the seam: shift its clock instead
            begin, fs = fs[0] / (4 * Q) * dur - dur, [f - fs[0] for f in fs]
        shapes = [[line([p[v] for v in tri], True) for p in P] for tri in combinations(range(4), 3)]
        shapes.append(["".join(line([p[a], p[b]]) for a, b in combinations(range(4), 2)) for p in P])
        pre = fs[0] > 0
        ks = [0] * pre + fs + [4 * Q]
        pad = lambda v, a, b: [a] * pre + v + [b]
        kt = f' keyTimes="{";".join(o(k / (4 * Q), 4) for k in ks)}" begin="{begin:g}s"'
        g = "".join(f'<path {"stroke-width=" + chr(34) + "1.6" + chr(34) if e == 4 else "stroke=" + chr(34) + "none" + chr(34)} d="{d[1]}">'
                    + anim("d", pad(d, d[0], d[-1]), dur, kt) + "</path>" for e, d in enumerate(shapes))
        op = ["0"] + ["1"] * (m - 1) + ["0"]
        out.append(f'<g fill="{AMBER}" fill-opacity=".10" stroke="{AMBER}" opacity="{int(i == 0)}">{anim("opacity", pad(op, "0", "0"), dur, kt)}{g}</g>')
    for i in range(8):
        S = [P[i] for P in fr[:Q + 1]]
        out.append(el("circle", f'fill="#fff" stroke="{INK}" stroke-width="1.3"', dur / 4, **dots(S, r=[n(2.3 + 1.6 * s[2]) for s in S])))
    return "".join(out)


def wave():
    """Two coherent states meet in a harmonic trap. The height is |psi| of the exact solution, which
    repeats every half period. The line through the middle of the packets is amber."""
    N, dur, R, M, a = 32, 12, 21, 58, 2.5
    out = []
    for r in range(R):
        y = -2.5 + 5 * r / (R - 1)
        ds = []
        for f in range(N + 1):
            t = f / N * math.pi + .5
            pts = []
            for m in range(M):
                x = -4.4 + 8.8 * m / (M - 1)
                gp, gm = math.exp(-(x - a * cos(t)) ** 2 / 2), math.exp(-(x + a * cos(t)) ** 2 / 2)
                rho = (gp * gp + gm * gm + 2 * gp * gm * cos(2 * a * sin(t) * x)) * math.exp(-y * y)
                X, Y, Z = rot((x * .35, math.sqrt(max(rho, 0)) * .82, y * .5), 0, 2, -.42)
                sx, sy, _ = cam((X, Y - .50, Z), .50, 7, 42)
                pts.append((sx - 4, sy))
            ds.append(line(pts))
        mid = r == R // 2
        out.append(el("path", f'fill="#fff" stroke="{AMBER if mid else mix(LINE, INK, .12 + .68 * r / (R - 1))}" stroke-width="{1.8 if mid else 1}"', dur, d=ds))
    return "".join(out)


LATTICE = ((.66, 0, .10), (.20, .60, .06), (-.16, .12, .62))      # basis vectors
NEAR, NOISE = (1, 1, 1), (.17, .13, -.12)                          # closest point (in basis coordinates) and error


def lattice():
    """The problem behind ML-KEM and ML-DSA in 3D: find the lattice point (ringed) closest to a
    noisy target (amber). Real schemes use hundreds of dimensions."""
    N, dur = 40, 30
    at = lambda c: tuple(sum(c[i] * LATTICE[i][m] for i in range(3)) for m in range(3))
    I = [c for c in product(range(-3, 4), repeat=3) if math.hypot(*at(c)) < 1.36]
    view = lambda p, f: cam(rot(p, 0, 2, f / N * TAU), .36, 5.2, 46)
    out = []
    for a, b in combinations(I, 2):
        if sorted(abs(x - y) for x, y in zip(a, b)) == [0, 0, 1]:
            S = [(view(at(a), f), view(at(b), f)) for f in range(N + 1)]
            out.append(el("path", f'stroke="{INK}" stroke-width=".8"', dur, d=[line([u[:2], v[:2]]) for u, v in S],
                          stroke_opacity=[o(.12 + .28 * (u[2] + v[2] + 2.6) / 5.2) for u, v in S]))
    for c in I:
        S = [view(at(c), f) for f in range(N + 1)]
        nr = [(s[2] + 1.4) / 2.8 for s in S]
        out.append(el("circle", f'fill="{INK}"', dur, **dots(S, r=[n(1 + 1.5 * v) for v in nr], opacity=[o(.22 + .7 * v) for v in nr])))
    A, B = ([view(p, f) for f in range(N + 1)] for p in (at(NEAR), tuple(x + e for x, e in zip(at(NEAR), NOISE))))
    out.append(el("path", f'stroke="{AMBER}" stroke-width="1.8"', dur, d=[line([a[:2], b[:2]]) for a, b in zip(A, B)]))
    out.append(el("circle", f'r="6.5" stroke="{INK}" stroke-width="1.4"', dur, **dots(A)))
    out.append(el("circle", f'r="3.6" fill="{AMBER}"', dur, **dots(B)))
    return "".join(out)


def federation():
    """One federated round: ten clients send updates to the server, then the server sends one new
    model back (amber). Clients never talk to each other, so there are only spokes."""
    N, dur, h = 30, 9, .52
    r = math.sqrt(1 - h * h)
    V = [(r * cos((k + s) * TAU / 5), y, r * sin((k + s) * TAU / 5)) for y, s in ((h, 0), (-h, .5)) for k in range(5)]
    fr = [[cam(rot(v, 0, 2, (f / N + .3) * TAU / 5), .36, 4.2, 69) for v in V] for f in range(N + 1)]
    up = [min(1, max(0, (f / N - .04) / .40)) for f in range(N + 1)]          # clients -> server
    dn = [min(1, max(0, (f / N - .54) / .40)) for f in range(N + 1)]          # server -> clients
    vis = lambda t: str(int(0 < t < 1))
    back, front = [], []
    for i in range(10):
        S = [P[i] for P in fr]
        nr = [(s[2] + 1) / 2 for s in S]
        g = el("path", f'stroke="{INK}"', dur, d=[line([(0, 0), s[:2]]) for s in S], stroke_opacity=[o(.12 + .28 * v) for v in nr])
        for u, col in (([1 - t for t in up], INK), (dn, AMBER)):
            g += el("circle", f'r="2.6" fill="{col}"', dur, cx=[n(s[0] * t) for s, t in zip(S, u)], cy=[n(s[1] * t) for s, t in zip(S, u)], opacity=[vis(t) for t in u])
        g += el("circle", 'fill="#fff" stroke-width="1.3"', dur, **dots(S, r=[n(4 + 3 * v) for v in nr], stroke=[mix(LINE, INK, .25 + .75 * v) for v in nr]))
        (front if S[0][2] + S[-1][2] > 0 else back).append((S[0][2], g))
    hub = f'<circle r="13" fill="#fff" stroke="{INK}" stroke-width="1.5"/><path d="M-5 -4H5M-5 0H5M-5 4H5" stroke="{INK}" stroke-width="1.5"/>'
    return "".join(g for _, g in sorted(back)) + hub + "".join(g for _, g in sorted(front))


def pondok():
    """A pondok, Indonesian for a small lodge or shelter: a thatched hut on stilts. The amber door
    is the one machine inside; the devices around it are the people it serves."""
    N, dur, RG = 32, 20, 1.42
    yaw = lambda f: -.60 + .16 * sin(f / N * TAU)
    F_ = range(N + 1)
    pj = lambda p, f: cam(rot((p[0], p[1] + .12, p[2]), 0, 2, yaw(f)), .26, 5.5, 53)
    def poly(ps, fill="#fff", stroke=INK, w=1.1):
        return el("path", f'fill="{fill}" stroke="{stroke}" stroke-width="{w}"', dur, d=[line([pj(p, f)[:2] for p in ps], True) for f in F_])
    def seg(a, b, col=LINE, w=1):
        return el("path", f'stroke="{col}" stroke-width="{w}"', dur, d=[line([pj(a, f)[:2], pj(b, f)[:2]]) for f in F_])
    sd = -1 if pj((-1, 0, 0), 0)[2] > pj((1, 0, 0), 0)[2] else 1          # the side wall that faces the viewer
    def box(x0, x1, y0, y1, z0, z1):
        xs = x0 if sd < 0 else x1
        return poly([(xs, y0, z0), (xs, y0, z1), (xs, y1, z1), (xs, y1, z0)], "#F3F4F6") + poly([(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)]) + \
            poly([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
    X, Z, F, T = .70, .62, -.52, .10                                      # half width, half depth, floor, wall top
    out = []
    for z in (-.55, .55):
        for x in (.60 * -sd, 0, .60 * sd):
            out.append(box(x - .045, x + .045, -.98, F, z - .045, z + .045))
    out.append(box(-.86, .86, F, F + .07, -.78, .86))
    xs, fl = X * sd, F + .07
    out.append(poly([(xs, fl, -Z), (xs, fl, Z), (xs, T, Z), (xs, T, -Z)], "#F3F4F6"))
    out.append(poly([(-X, fl, Z), (X, fl, Z), (X, T, Z), (0, .86, Z), (-X, T, Z)]))
    for k in range(1, 7):                                                  # wall boards
        z, x = -Z + 2 * Z * k / 7, -X + 2 * X * k / 7
        out.append(seg((xs, fl, z), (xs, T, z)))
        if abs(x) > .25:
            out.append(seg((x, fl, Z), (x, T, Z)))
    out.append(poly([(-.20, fl, Z), (.20, fl, Z), (.20, .08, Z), (-.20, .08, Z)], AMBER, INK))
    for k in range(1, 4):                                                  # steps
        out.append(seg((-.18, F + .07 - .12 * k, .86 + .10 * k), (.18, F + .07 - .12 * k, .86 + .10 * k), INK, 1.1))
    for x in (-.18, .18):
        out.append(seg((x, F + .05, .86), (x, -.98, 1.24), INK, 1.1))
    ex, ey, ry, rz = 1.02, -.10, 1.02, .90                                # eaves, ridge, roof half length
    out.append(poly([(ex * sd, ey, -rz), (ex * sd, ey, rz), (0, ry, rz), (0, ry, -rz)]))
    for k in range(1, 14):                                                # thatch
        z = -rz + 2 * rz * k / 14
        out.append(seg((ex * sd, ey, z), (0, ry, z), "#B6BCC8", .9))
    out.append(seg((ex * sd * .5, (ey + ry) / 2, -rz), (ex * sd * .5, (ey + ry) / 2, rz), INK, .9))
    out.append(poly([(-ex, ey, rz), (0, ry, rz), (ex, ey, rz), (ex - .13, ey, rz), (0, ry - .16, rz), (-ex + .13, ey, rz)]))
    orb = lambda a: cam((RG * cos(a), -.50, RG * sin(a)), .26, 5.5, 53)
    ring = [orb(t * TAU / 48)[:2] for t in range(48)]
    back, front, K = [], [], 5
    for k in range(K):                                                     # K devices: 1/K of a turn is a full loop
        S = [orb((k + f / N) * TAU / K) for f in F_]
        sc = [5.5 / (5.5 - s[2]) for s in S]
        rect = lambda a, b, c, d: [line([(s[0] + x * u, s[1] + y * u) for x, y in ((a, b), (c, b), (c, d), (a, d))], True) for s, u in zip(S, sc)]
        for lst, sg in ((back, -1), (front, 1)):
            op = [str(int(s[2] * sg > 0)) for s in S]
            if "1" in op:
                g = el("path", f'fill="#fff" stroke="{INK}" stroke-width="1.3"', dur, d=rect(-4.6, -7.6, 4.6, 7.6))
                g += el("path", f'stroke="{INK}"', dur, d=[line([(s[0] - 1.2 * u, s[1] + 5 * u), (s[0] + 1.2 * u, s[1] + 5 * u)]) for s, u in zip(S, sc)])
                lst.append(f'<g opacity="{op[0]}">{anim("opacity", op, dur, " calcMode=" + chr(34) + "discrete" + chr(34))}{g}</g>')
    return f'<path d="{line(ring[24:] + ring[:1])}" stroke="{LINE}"/>' + "".join(back) + "".join(out) + f'<path d="{line(ring[:25])}" stroke="{LINE}"/>' + "".join(front)


# instruction, column, qubits; the first qubit of cx is the control
CIRCUIT = [("h", 0, (0,)), ("cx", 1, (0, 1)), ("s", 2, (0,)), ("cx", 2, (1, 2)), ("t", 3, (1,)), ("h", 4, (2,)), ("h", 4, (0,))]


def mutants():
    """A three-qubit circuit with solid gates. One instruction at a time is lifted out (amber),
    which is the one mutation operator of qmutate; the dashed outline is the gap it leaves."""
    N, dur, s = 56, 24.5, .25
    X, Z = (lambda i: (i - 2) * .70), (lambda j: (j - 1) * .84)
    yaw = lambda f: .50 + .10 * sin(f / N * TAU)
    F_ = range(N + 1)
    def pj(p, f):
        q = cam(rot(p, 0, 2, yaw(f)), .56, 7, 42)
        return q[0] - 5, q[1] + 13, q[2]
    out = [el("path", f'stroke="#9CA3AF"', dur, d=[line([pj((-1.95, 0, Z(j)), f)[:2], pj((1.95, 0, Z(j)), f)[:2]]) for f in F_]) for j in range(3)]
    arc = lambda cy, a0, a1: [(.40 * cos(a0 + (a1 - a0) * t / 7), cy + .28 * sin(a0 + (a1 - a0) * t / 7)) for t in range(8)]
    GL = {"h": [[(-.38, .55), (-.38, -.55)], [(.38, .55), (.38, -.55)], [(-.38, 0), (.38, 0)]], "t": [[(-.42, .55), (.42, .55)], [(0, .55), (0, -.55)]],
          "s": [arc(.27, .5, math.pi * 1.5) + arc(-.27, math.pi / 2, -math.pi + .5)],
          "cx": [[(.58 * cos(t * TAU / 14), .58 * sin(t * TAU / 14)) for t in range(15)], [(-.58, 0), (.58, 0)], [(0, .58), (0, -.58)]]}
    parts = []
    for gi, (name, i, qs) in enumerate(CIRCUIT):
        lift = []
        for f in F_:
            u = (f / N * len(CIRCUIT) - gi) % len(CIRCUIT)
            lift.append(min(1, 1.3 * sin(math.pi * u)) if 0 < u < 1 else 0)
        col = [mix(INK, "#C96A00", 3 * l) for l in lift]
        face = [mix("#FFFFFF", "#FFC24D", 3 * l) for l in lift]
        shade = [mix("#E5E7EB", "#F59300", 3 * l) for l in lift]
        x = X(i)
        at = lambda p, f: pj((x + p[0], p[1] + .95 * lift[f], p[2]), f)[:2]
        put = lambda z, body: parts.append((pj((x, 0, z), 0)[2], body))
        for q in qs:
            z = Z(q)
            hole = [(-s, -s), (-s, s), (s, s), (s, -s)] if q == qs[-1] else [(.10 * cos(t * TAU / 10), .10 * sin(t * TAU / 10)) for t in range(10)]
            out.append(el("path", f'stroke="{GREY}" stroke-dasharray="2.5 2.5"', dur, d=[line([pj((x + a, 0, z + b), f)[:2] for a, b in hole], True) for f in F_], stroke_opacity=[o(3 * l) for l in lift]))
        if name == "cx":
            zc, zt = Z(qs[0]), Z(qs[1])
            put((zc + zt) / 2 - .01, el("path", 'stroke-width="1.5"', dur, d=[line([at((0, 0, zc), f), at((0, 0, zt - s), f)]) for f in F_], stroke=col))
            put(zc, el("circle", 'r="3.4"', dur, fill=col, **dots([at((0, 0, zc), f) for f in F_])))
        z = Z(qs[-1])
        sx = -s if pj((-1, 0, 0), 0)[2] > pj((1, 0, 0), 0)[2] else s
        body = ""
        for pts, fill in (([(sx, -s, -s), (sx, -s, s), (sx, s, s), (sx, s, -s)], shade), ([(-s, s, -s), (-s, s, s), (s, s, s), (s, s, -s)], face), ([(-s, -s, s), (s, -s, s), (s, s, s), (-s, s, s)], face)):
            body += el("path", "", dur, d=[line([at((a, b, z + c), f) for a, b, c in pts], True) for f in F_], fill=fill, stroke=col)
        body += el("path", f'stroke="{INK}" stroke-width="1.5"', dur, d=["".join(line([at((a * s, b * s, z + s), f) for a, b in st]) for st in GL[name]) for f in F_])
        put(z, body)
    return "".join(out) + "".join(g for _, g in sorted(parts, key=lambda t: t[0]))


def coherent(j, th, ph):
    return [math.sqrt(math.comb(2 * j, i)) * cos(th / 2) ** (2 * j - i) * sin(th / 2) ** i * cmath.exp(1j * i * ph) for i in range(2 * j + 1)]


def husimi_frames(j=20, k=6.0, p=math.pi / 2, kicks=4, steps=3):
    """States of the quantum kicked top, U = exp(-i k Jz^2 / 2j) exp(-i p Jy), sampled inside each
    rotation and twist, as in scripts/make_banner.py of quantum-ai-lab."""
    D = 2 * j + 1
    c = [0.0] + [.5 * math.sqrt(j * (j + 1) - (j - i) * (j - i + 1)) * p / steps for i in range(1, D)] + [0.0]
    def precess(x):                                        # Taylor series of exp(-i p Jy / steps), a real tridiagonal matrix
        y, t = x[:], x[:]
        for q in range(1, 70):
            t = [((c[i] * t[i - 1] if i else 0) - (c[i + 1] * t[i + 1] if i < D - 1 else 0)) / q for i in range(D)]
            y = [a + b for a, b in zip(y, t)]
        return y
    tw = [cmath.exp(-1j * k / (2 * j) / steps * (j - i) ** 2) for i in range(D)]
    S = [coherent(j, math.pi / 2.6, math.pi / 2)]
    for _ in range(kicks):
        for f in (precess, lambda x: [a * b for a, b in zip(x, tw)]):
            for _ in range(steps):
                S.append(f(S[-1]))
    return S


def kicked_top():
    """The quantum kicked top of quantum-ai-lab: a spin state spreads into chaos and is then
    time-reversed. The area of each dot follows the Husimi function at that point of the sphere."""
    S, R, tilt, dur, M = husimi_frames(), 70, .42, 18, 900
    view = lambda th, ph: cam((-sin(th) * cos(ph), cos(th), sin(th) * sin(ph)), tilt, 1e6, R)   # +y faces the viewer
    pts = [(math.acos(1 - 2 * (i + .5) / M), i * math.pi * (3 - math.sqrt(5)) % TAU) for i in range(M)]   # even spacing
    bra = [[v.conjugate() for v in coherent(20, *p)] for p in pts]
    Q = []
    for psi in S:
        q = [abs(sum(x * y for x, y in zip(b, psi))) ** 2 for b in bra]
        top = max(q)
        Q.append([v / top for v in q])
    grid = []
    for ring in [[(math.radians(90 - a), t * TAU / 72) for t in range(73)] for a in (-60, -30, 0, 30, 60)] + [[(t * math.pi / 36, math.radians(a)) for t in range(37)] for a in range(0, 360, 30)]:
        P = [view(*p) for p in ring]
        grid += [line([a[:2], b[:2]]) for a, b in zip(P, P[1:]) if a[2] > 0 and b[2] > 0]
    out = [f'<circle r="{R}" fill="#fff"/><path d="{"".join(grid)}" stroke="#E3E6EC"/>']
    for i, p in enumerate(pts):
        x, y, z = view(*p)
        if z > .06:
            r = [2.9 * math.sqrt(q[i]) for q in Q]
            r = [n(v) if v > .25 else "0" for v in r + r[-2::-1]]
            if set(r) != {"0"}:
                out.append(el("circle", f'cx="{n(x)}" cy="{n(y)}"', dur, r=r))
    return f'{out[0]}<g fill="{AMBER}">{"".join(out[1:])}</g><circle r="{R}" stroke="{INK}" stroke-width="1.3"/>'


# ---- card ------------------------------------------------------------------

CARDS = {   # repo -> (drawing, three lines of text)
    "Quantum-Machine-Learning": (tesseract, ("A hybrid VQC, quantum kernel", "SVMs and classical models,", "tuned on equal budgets")),
    "quantum-chaos-framework": (syk, ("Level statistics, OTOCs and", "spectral form factors for SYK", "and Hubbard models")),
    "quantum-simulation": (wave, ("Split-step solvers for the", "Schrödinger and Gross–Pitaevskii", "equations in 1D, 2D and 3D")),
    "Quantum-crypto": (lattice, ("Shor’s algorithm against RSA,", "and the lattice problems behind", "ML-KEM and ML-DSA")),
    "Q-Edge": (federation, ("Federated learning with hybrid", "quantum-classical models and", "post-quantum protected updates")),
    "pondok-ai": (pondok, ("A private AI chat on one", "machine, shared with a", "classroom or office")),
    "qmutate": (mutants, ("Mutation testing for Qiskit:", "remove one instruction, then", "see if your tests notice")),
    "quantum-ai-lab": (kicked_top, ("Shor, VQE, quantum ML and", "quantum chaos, written in", "plain NumPy")),
}
LANG_COLOR = {"Python": "#3572A5", "TypeScript": "#3178C6", "JavaScript": "#F1E05A", "Jupyter Notebook": "#DA5B0B", "Dart": "#00B4AB", "HTML": "#E34C26"}


def card(repo: dict) -> str:
    name, lang, stars = repo["name"], repo.get("language") or "", repo.get("stargazers_count", 0)
    stars = f"{stars / 1000:.1f}k" if stars >= 1000 else str(stars)
    draw, text = CARDS[name]
    art = draw()
    still = re.sub(r"<animate [^>]*/>", "", art)
    body = "".join(f'<tspan x="22" y="{68 + 18.5 * i:g}">{escape(t)}</tspan>' for i, t in enumerate(text))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" role="img" aria-label="{escape(name)}: {escape(" ".join(text))}. {escape(lang)}, {stars} stars">
<title>{escape(name)}</title>
<style>text{{font-family:{SANS}}}.still{{display:none}}@media (prefers-reduced-motion:reduce){{.move{{display:none}}.still{{display:inline}}}}</style>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="14" fill="#fff" stroke="#E5E7EB" stroke-width="1.5"/>
<g transform="translate({CX} {CY})" stroke-linecap="round" stroke-linejoin="round"><g class="move">{art}</g><g class="still">{still}</g></g>
<text x="22" y="40" font-size="16" font-weight="600" fill="{INK}">{escape(name)}</text>
<text font-size="13" fill="#4B5563">{body}</text>
<circle cx="26.5" cy="147" r="4.5" fill="{LANG_COLOR.get(lang, "#9CA3AF")}"/><text x="37" y="151.5" font-size="12.5" fill="{GREY}">{escape(lang)}<tspan dx="12">☆ {stars}</tspan></text>
</svg>
'''
