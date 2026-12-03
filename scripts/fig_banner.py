"""README banner: title, one plain line, one handwritten line."""
from figlib import *
W, H = 1280, 300


def build(mode):
    c = PAL[mode]
    o = [f'<line x1="64" y1="48" x2="{W - 64}" y2="48" stroke="{c["ink"]}" stroke-width="1"/>',
         f'<line x1="64" y1="{H - 48}" x2="{W - 64}" y2="{H - 48}" stroke="{c["rule"]}" stroke-width="1"/>',
         f'<text x="64" y="40" font-family="{SANS}" font-size="12" font-weight="600" fill="{c["accent"]}">TECHNICAL NOTE  ·  PERPS SIDE QUEST  ·  READ-ONLY</text>',
         f'<text x="64" y="140" font-family="{SERIF}" font-size="68" font-weight="600" fill="{c["ink"]}">Copy-Lag Lab</text>',
         f'<text x="64" y="188" font-family="{SANS}" font-size="20" fill="{c["muted"]}">How much of a verified Hyperliquid wallet\'s edge is left when you copy it late, after fees.</text>',
         note_img("banner-tag", mode, 64, 204, 420),
         f'<text x="{W - 64}" y="{H - 20}" text-anchor="end" font-family="{SANS}" font-size="12" fill="{c["muted"]}">Part of Herd of Top Traders  ·  no edge claimed</text>']
    return "\n".join(o)


if __name__ == "__main__":
    d = ROOT / "docs"
    for mode in ("light", "dark"):
        p = d / "figures" / "src" / f"banner-{mode}.html"
        p.write_text(wrap("banner", "Copy-Lag Lab", "Title banner of the Copy-Lag Lab repository.", W, H, build(mode), mode))
        export(p, d / f"banner-{mode}.png", check=False)
