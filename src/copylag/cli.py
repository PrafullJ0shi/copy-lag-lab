from __future__ import annotations
import argparse
from pathlib import Path
from . import pipeline


def main(argv=None):
    ap = argparse.ArgumentParser(prog="copylag", description="Delay-to-edge curves for Hyperliquid wallets (read-only).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("fetch", "run"):
        p = sub.add_parser(name, help="download fills and candles" if name == "fetch" else "fetch, then analyze")
        p.add_argument("--wallets", default="data/wallets_sample.txt")
        p.add_argument("--limit", type=int, default=None, help="only the first N wallets")
        p.add_argument("--root", default=".")
    a = sub.add_parser("analyze", help="trips and candles on disk -> curves, ranking, Herd weights")
    a.add_argument("--root", default=".")
    a.add_argument("--trips", default=None)
    a.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    (root / "results").mkdir(exist_ok=True)
    if args.cmd in ("fetch", "run"):
        pipeline.fetch(Path(args.wallets), root, args.limit)
    if args.cmd in ("analyze", "run"):
        pipeline.analyze(root, Path(args.trips) if getattr(args, "trips", None) else None,
                         Path(args.out) if getattr(args, "out", None) else None)


if __name__ == "__main__":
    main()
