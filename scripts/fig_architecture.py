"""Figure 1: how it works. 6 nodes, right-angle (here straight) connectors, accent on two."""
from pathlib import Path
from figlib import *

W, H = 1200, 260
NODES = [
    ("Public API", "fills and", "1-minute candles", False),
    ("Trips", "flat to flat,", "per wallet and coin", False),
    ("Delay model", "0, 10 s, 1, 5, 15 min", "less 15 bps cost", True),
    ("Curve", "mean return per", "delay, per wallet", False),
    ("Ranking", "first half ranks,", "second half tests", False),
    ("Herd weight", "JSON and CSV,", "0 to 1", True),
]
NW, NH, GAP, X0, Y0 = 160, 88, 36, 28, 56


def build(mode):
    c = PAL[mode]
    out = []
    for i in range(5):
        x1 = X0 + i * (NW + GAP) + NW
        y = Y0 + NH // 2
        out.append(f'<line x1="{x1}" y1="{y}" x2="{x1 + GAP}" y2="{y}" stroke="{c["muted"]}" stroke-width="1.25" marker-end="url(#arch-ar)"/>')
    for i, (name, a, b, focal) in enumerate(NODES):
        x = X0 + i * (NW + GAP)
        out.append(f'<rect x="{x}" y="{Y0}" width="{NW}" height="{NH}" rx="6" fill="{c["tint"] if focal else c["paper"]}" stroke="{c["accent"] if focal else c["ink"]}" stroke-width="{1.5 if focal else 1}"/>')
        out.append(f'<text x="{x + NW // 2}" y="{Y0 + 32}" text-anchor="middle" font-family="{SANS}" font-weight="600" font-size="16" fill="{c["ink"]}">{name}</text>')
        out.append(f'<text x="{x + NW // 2}" y="{Y0 + 54}" text-anchor="middle" font-family="{SANS}" font-size="12" fill="{c["muted"]}">{a}</text>')
        out.append(f'<text x="{x + NW // 2}" y="{Y0 + 72}" text-anchor="middle" font-family="{SANS}" font-size="12" fill="{c["muted"]}">{b}</text>')
        out.append(f'<text x="{x}" y="{Y0 - 16}" font-family="{SANS}" font-weight="600" font-size="12" fill="{c["accent"] if focal else c["muted"]}">{i + 1}</text>')
    # two handwritten notes, one under each accent node
    out.append(note_img("arch-delay", mode, X0 + 2 * (NW + GAP) + 4, Y0 + NH + 28, 150))
    out.append(note_img("arch-weight", mode, X0 + 5 * (NW + GAP) - 36, Y0 + NH + 28, 190))
    out.append(f'<text x="{X0}" y="{H - 14}" font-family="{SANS}" font-size="12" fill="{c["muted"]}">Accent: the two steps that decide the result. Everything else is data handling.</text>')
    return "\n".join(out)


if __name__ == "__main__":
    d = ROOT / "docs" / "figures"
    (d / "src").mkdir(parents=True, exist_ok=True)
    for mode in ("light", "dark"):
        html = wrap("arch", "How Copy-Lag Lab works", "Six steps from public Hyperliquid data to a copyability weight for Herd.", W, H, build(mode), mode)
        p = d / "src" / f"architecture-{mode}.html"
        p.write_text(html)
        export(p, d / f"architecture-{mode}.png", check=(mode == "light"))
