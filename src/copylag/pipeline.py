"""fetch: download fills and candles. analyze: trips -> curves -> ranking -> Herd weights."""
from __future__ import annotations
import csv, json, time
from pathlib import Path
from . import api
from .delay import DELAYS_S, ROUND_TRIP, Tape, trip_returns
from .stats import cluster_mean_ci, spearman, weights_from
from .trips import build_trips

TRIP_COLS = ["wallet", "coin", "side", "entry_ms", "exit_ms", "entry_px", "exit_px", "n_fills"]


def log(msg: str) -> None:
    print(msg, flush=True)


def read_wallets(path: Path, limit: int | None) -> list[str]:
    ws = [w.strip().lower() for w in path.read_text().split() if w.strip()]
    return ws[:limit] if limit else ws


def fetch(wallets_file: Path, root: Path, limit: int | None = None, window_days: float = 3.4) -> dict:
    cache = root / "data" / "cache" / "fills"
    cdir = root / "data" / "candles"
    now = int(time.time() * 1000)
    perps = api.perp_names()
    btc = api.candles("BTC", now - int(window_days * 86400_000), now)
    start_ms = int(btc[0]["t"])
    wallets = read_wallets(wallets_file, limit)
    log(f"window: {time.strftime('%Y-%m-%d %H:%M', time.gmtime(start_ms/1000))} to "
        f"{time.strftime('%Y-%m-%d %H:%M', time.gmtime(now/1000))} UTC, wallets: {len(wallets)}")
    counts: dict = {"wallets_asked": len(wallets)}
    trips: list[dict] = []
    for i, w in enumerate(wallets, 1):
        p = cache / f"{w}.json.gz"
        if p.exists():
            fl = api.load_gz(p)
        else:
            fl = api.fills(w, start_ms, now)
            api.save_gz(p, fl)
        if fl:
            counts["wallets_with_fills"] = counts.get("wallets_with_fills", 0) + 1
        counts["fills"] = counts.get("fills", 0) + len(fl)
        trips += build_trips(w, fl, perps, counts)
        if i % 25 == 0:
            log(f"  {i}/{len(wallets)} wallets, {len(trips)} trips so far")
    coins = sorted({t["coin"] for t in trips})
    for c in coins:
        p = cdir / f"{c}.json.gz"
        if not p.exists():
            api.save_gz(p, api.candles(c, start_ms, now))
    counts["trips_closed_in_window"] = len(trips)
    with open(root / "results" / "trips.csv", "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=TRIP_COLS, extrasaction="ignore")
        wr.writeheader()
        wr.writerows(trips)
    meta = {"window_start_ms": start_ms, "fetch_ms": now, "counts": counts, "coins": coins}
    (root / "results" / "fetch.json").write_text(json.dumps(meta, indent=1))
    log(f"trips closed inside the window: {len(trips)} on {len(coins)} coins")
    return meta


def load_trips(path: Path) -> list[dict]:
    rows = []
    with open(path) as fh:
        for r in csv.DictReader(fh):
            for k in ("side", "entry_ms", "exit_ms", "n_fills"):
                r[k] = int(r[k])
            for k in ("entry_px", "exit_px"):
                r[k] = float(r[k])
            rows.append(r)
    return rows


def mean(x):
    return sum(x) / len(x) if x else None


def analyze(root: Path, tripfile: Path | None = None, out: Path | None = None, min_trips: int = 5) -> dict:
    tripfile = tripfile or root / "results" / "trips.csv"
    out = out or root / "results"
    trips = load_trips(tripfile)
    tapes = {}
    for c in sorted({t["coin"] for t in trips}):
        p = root / "data" / "candles" / f"{c}.json.gz"
        if p.exists():
            tapes[c] = Tape(api.load_gz(p))
    priced, dropped_tape, dropped_late = [], 0, 0
    for t in trips:
        tp = tapes.get(t["coin"])
        r = trip_returns(t, tp) if tp else None
        if r is None:
            dropped_late += 1
            continue
        t["g"] = r
        priced.append(t)
    if not priced:
        raise SystemExit("no trips could be priced")
    ws = min(tp.start_ms for tp in tapes.values())
    we = max(tp.end_ms for tp in tapes.values())
    mid = (ws + we) // 2
    log(f"priced trips: {len(priced)} (dropped for no candle cover: {dropped_late})")

    by_w: dict[str, list[dict]] = {}
    for t in priced:
        by_w.setdefault(t["wallet"], []).append(t)

    def net(t, d):
        return t["g"][d] - ROUND_TRIP

    # A. pooled curve
    curve = {}
    for d in DELAYS_S:
        gross = cluster_mean_ci({w: [t["g"][d] for t in ts] for w, ts in by_w.items()})
        netc = cluster_mean_ci({w: [net(t, d) for t in ts] for w, ts in by_w.items()})
        curve[d] = {"gross": gross, "net": netc}

    # per-wallet curves
    with open(out / "curves.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["wallet", "trips"] + [f"gross_{d}s" for d in DELAYS_S] + [f"net_{d}s" for d in DELAYS_S] + ["retained_60s", "retained_300s"])
        for w, ts in sorted(by_w.items()):
            g = {d: mean([t["g"][d] for t in ts]) for d in DELAYS_S}
            ret = lambda d: (g[d] / g[0]) if (g[0] > 0 and len(ts) >= 10) else ""
            wr.writerow([w, len(ts)] + [f"{g[d]:.6f}" for d in DELAYS_S] + [f"{g[d]-ROUND_TRIP:.6f}" for d in DELAYS_S] + [ret(60), ret(300)])

    # B. first half ranks, second half tests
    first = {w: [net(t, 60) for t in ts if t["entry_ms"] < mid] for w, ts in by_w.items()}
    second = {w: [net(t, 60) for t in ts if t["entry_ms"] >= mid] for w, ts in by_w.items()}
    m1 = {w: mean(v) for w, v in first.items() if v}
    c1 = {w: len(v) for w, v in first.items()}
    wt1 = weights_from(m1, c1, min_trips)
    m_all = {w: mean([net(t, 60) for t in ts]) for w, ts in by_w.items()}
    c_all = {w: len(ts) for w, ts in by_w.items()}
    wt_all = weights_from(m_all, c_all, min_trips)
    test_pool = {w: v for w, v in second.items() if len(v) >= min_trips}
    sel = {w: v for w, v in test_pool.items() if wt1.get(w, 0) > 0}
    B = {"weighted": cluster_mean_ci(sel), "all_eligible": cluster_mean_ci(test_pool),
         "unweighted_in_second_half_only": cluster_mean_ci({w: v for w, v in test_pool.items() if wt1.get(w, 0) == 0})}
    both = [w for w in by_w if len(first[w]) >= min_trips and len(second[w]) >= min_trips]
    rho = spearman([mean(first[w]) for w in both], [mean(second[w]) for w in both])

    with open(out / "ranking.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["wallet", "trips", "net_60s_first_half", "weight_first_half", "net_60s_all", "weight_all", "net_60s_second_half", "trips_first_half", "trips_second_half"])
        for w in sorted(by_w, key=lambda x: -wt_all[x]):
            f = lambda x: "" if x is None else f"{x:.6f}"
            wr.writerow([w, c_all[w], f(m1.get(w)), f"{wt1.get(w, 0):.4f}", f(m_all[w]), f"{wt_all[w]:.4f}", f(mean(second[w]) if second[w] else None), len(first[w]), len(second[w])])
    (out / "herd_weights.json").write_text(json.dumps({
        "what": "copyability weight in (0,1], 0 = not copyable or too few trips. Ranking aid, not a claim.",
        "delay_s": 60, "min_trips": min_trips,
        "window_start_ms": ws, "window_end_ms": we,
        "weights_full_window": {w: round(v, 4) for w, v in wt_all.items() if v > 0},
        "weights_first_half": {w: round(v, 4) for w, v in wt1.items() if v > 0}}, indent=1))

    fetch_meta = {}
    if (root / "results" / "fetch.json").exists():
        fetch_meta = json.loads((root / "results" / "fetch.json").read_text())
    sizes = [len(ts) for ts in by_w.values()]
    summary = {
        "window_start_ms": ws, "window_end_ms": we, "split_ms": mid,
        "round_trip_cost": ROUND_TRIP, "delays_s": DELAYS_S,
        "trips_priced": len(priced), "trips_dropped_no_cover": dropped_late,
        "wallets_with_priced_trips": len(by_w),
        "wallets_with_min_trips_window": sum(1 for s in sizes if s >= min_trips),
        "wallets_with_10_trips": sum(1 for s in sizes if s >= 10),
        "median_hold_minutes": sorted((t["exit_ms"] - t["entry_ms"]) / 60000 for t in priced)[len(priced) // 2],
        "curve": curve, "outcome_B": B, "spearman_first_vs_second": rho, "wallets_in_spearman": len(both),
        "weighted_wallets_first_half": sum(1 for v in wt1.values() if v > 0),
        "weighted_wallets_full": sum(1 for v in wt_all.values() if v > 0),
        "fetch": fetch_meta.get("counts", {}),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    log(f"wrote curves.csv, ranking.csv, herd_weights.json, summary.json to {out}")
    return summary
