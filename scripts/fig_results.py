"""Figures 2 and 3 from results/*.  Reads only files written by `copylag analyze`."""
import csv, json, sys
from pathlib import Path
from figlib import *

R = ROOT / "results"
S = json.loads((R / "summary.json").read_text())
BPS = 1e4


def axis_text(x, y, s, c, anchor="middle", size=12, weight=400, fill=None):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{SANS}" font-size="{size}" font-weight="{weight}" fill="{fill or c["muted"]}">{s}</text>'


def fig_curve(mode, notes):
    """Pooled mean return per trip against delay, gross and net, with 95% cluster-bootstrap interval."""
    c = PAL[mode]
    W, H = 760, 400
    L, Rr, T, B = 84, 150, 40, 76
    pw, ph = W - L - Rr, H - T - B
    delays = S["delays_s"]
    vals = {k: [S["curve"][str(d)][k] for d in delays] for k in ("gross", "net")}
    lo = min(v["lo"] for v in vals["net"] + vals["gross"]) * BPS
    hi = max(v["hi"] for v in vals["net"] + vals["gross"]) * BPS
    pad = (hi - lo) * 0.12 or 5
    lo, hi = lo - pad, hi + pad
    X = lambda i: L + pw * i / (len(delays) - 1)
    Y = lambda v: T + ph * (hi - v) / (hi - lo)
    o = []
    step = 10 if hi - lo < 80 else 20 if hi - lo < 160 else 50
    t = int(lo // step) * step
    while t <= hi:
        if lo <= t <= hi:
            o.append(f'<line x1="{L}" y1="{Y(t):.1f}" x2="{L + pw}" y2="{Y(t):.1f}" stroke="{c["ink"] if t == 0 else c["rule"]}" stroke-width="{1 if t == 0 else 0.5}"/>')
            o.append(axis_text(L - 8, Y(t) + 4, f"{t:+d}" if t else "0", c, "end"))
        t += step
    o.append(axis_text(L - 60, T + ph / 2, "", c))
    o.append(f'<text transform="translate(18 {T + ph/2:.0f}) rotate(-90)" text-anchor="middle" font-family="{SANS}" font-size="12" fill="{c["muted"]}">mean return per trip, basis points</text>')
    names = ["0 s", "10 s", "1 min", "5 min", "15 min"]
    for i, n in enumerate(names):
        o.append(axis_text(X(i), H - B + 22, n, c))
    o.append(axis_text(L + pw / 2, H - 20, "delay between the wallet's fill and your copy (10 s is approximate)", c))
    for key, col, w, dash in (("gross", c["muted"], 1.25, ""), ("net", c["accent"], 2, "")):
        pts = " ".join(f"{X(i):.1f},{Y(v['mean'] * BPS):.1f}" for i, v in enumerate(vals[key]))
        o.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{w}"/>')
        for i, v in enumerate(vals[key]):
            if key == "net":
                o.append(f'<line x1="{X(i):.1f}" y1="{Y(v["lo"] * BPS):.1f}" x2="{X(i):.1f}" y2="{Y(v["hi"] * BPS):.1f}" stroke="{col}" stroke-width="1"/>')
                for yy in (v["lo"], v["hi"]):
                    o.append(f'<line x1="{X(i) - 4:.1f}" y1="{Y(yy * BPS):.1f}" x2="{X(i) + 4:.1f}" y2="{Y(yy * BPS):.1f}" stroke="{col}" stroke-width="1"/>')
            o.append(f'<circle cx="{X(i):.1f}" cy="{Y(v["mean"] * BPS):.1f}" r="3" fill="{col}"/>')
    o.append(axis_text(X(4) + 12, Y(vals["gross"][4]["mean"] * BPS) + 4, "gross", c, "start"))
    o.append(axis_text(X(4) + 12, Y(vals["net"][4]["mean"] * BPS) + 4, "net of 15 bps", c, "start", fill=c["accent"], weight=600))
    for key, x, y, w in notes:
        o.append(note_img(key, mode, x, y, w))
    return wrap("curve", "Mean return per copied trip against delay", "Gross and net mean return per trip, in basis points, for delays from 0 seconds to 15 minutes, with 95 percent intervals.", W, H, "\n".join(o), mode)


def fig_carry(mode, notes):
    """First-half against second-half net return at 60 s per wallet."""
    c = PAL[mode]
    W, H = 560, 470
    L, Rr, T, B = 84, 24, 32, 110
    rows = [r for r in csv.DictReader(open(R / "ranking.csv"))]
    pts = []
    for r in rows:
        if int(r["trips_first_half"]) >= 5 and int(r["trips_second_half"]) >= 5:
            pts.append((float(r["net_60s_first_half"]) * BPS, float(r["net_60s_second_half"]) * BPS, float(r["weight_first_half"]) > 0, int(r["trips"])))
    xs = sorted(p[0] for p in pts); ys = sorted(p[1] for p in pts)
    q = lambda a, f: a[min(int(f * (len(a) - 1)), len(a) - 1)]
    m = max(abs(q(xs, .05)), abs(q(xs, .95)), abs(q(ys, .05)), abs(q(ys, .95)), 20)
    m = -(-int(m) // 100) * 100
    pw, ph = W - L - Rr, H - T - B
    X = lambda v: L + pw * (v + m) / (2 * m)
    Y = lambda v: T + ph * (m - v) / (2 * m)
    o = []
    for t in range(-m, m + 1, m // 2 if m >= 100 else m):
        o.append(f'<line x1="{L}" y1="{Y(t):.1f}" x2="{L + pw}" y2="{Y(t):.1f}" stroke="{c["ink"] if t == 0 else c["rule"]}" stroke-width="{1 if t == 0 else 0.5}"/>')
        o.append(f'<line x1="{X(t):.1f}" y1="{T}" x2="{X(t):.1f}" y2="{T + ph}" stroke="{c["ink"] if t == 0 else c["rule"]}" stroke-width="{1 if t == 0 else 0.5}"/>')
        o.append(axis_text(L - 8, Y(t) + 4, f"{t:+d}" if t else "0", c, "end"))
        o.append(axis_text(X(t), T + ph + 20, f"{t:+d}" if t else "0", c))
    out = 0
    for x, y, w, n in sorted(pts, key=lambda p: p[2]):
        if abs(x) > m or abs(y) > m:
            out += 1
            continue
        o.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{3.5 if w else 3}" fill="{c["accent"] if w else "none"}" stroke="{c["accent"] if w else c["muted"]}" stroke-width="1"/>')
    o.append(axis_text(L + pw / 2, H - 56, "first half: mean net return per trip at 60 s, bps", c))
    o.append(f'<text transform="translate(18 {T + ph/2:.0f}) rotate(-90)" text-anchor="middle" font-family="{SANS}" font-size="12" fill="{c["muted"]}">second half, bps</text>')
    o.append(axis_text(L, H - 40, f"{len(pts)} wallets with 5 or more trips in each half; {out} outside the axes.", c, "start"))
    o.append(axis_text(L, H - 22, "Filled: weight above 0 from the first half.", c, "start"))
    for key, x, y, w in notes:
        o.append(note_img(key, mode, x, y, w))
    return wrap("carry", "Does a wallet's copyability carry into the next half", "Scatter of first-half against second-half net return at 60 seconds, one point per wallet.", W, H, "\n".join(o), mode)


if __name__ == "__main__":
    d = ROOT / "docs" / "figures"
    (d / "src").mkdir(parents=True, exist_ok=True)
    notes = json.loads((ROOT / "scripts" / "fig_notes.json").read_text())
    for mode in ("light", "dark"):
        for name, fn in (("curve", fig_curve), ("carry", fig_carry)):
            p = d / "src" / f"{name}-{mode}.html"
            p.write_text(fn(mode, [tuple(n) for n in notes.get(name, [])]))
            export(p, d / f"{name}-{mode}.png", check=(mode == "light"))
