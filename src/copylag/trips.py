"""Turn a wallet's fills into round trips (flat to flat, per coin)."""
from __future__ import annotations

EPS = 1e-9


def build_trips(addr: str, fills: list[dict], perps: set[str], counts: dict) -> list[dict]:
    """Return trips that open and close inside the fill list.

    counts is updated with the number of dropped trips and fills by reason.
    """
    trips, live = [], {}
    for f in sorted(fills, key=lambda x: (x["time"], x["tid"])):
        coin = f["coin"]
        if coin not in perps:
            counts["fills_not_perp"] = counts.get("fills_not_perp", 0) + 1
            continue
        sz = float(f["sz"])
        before = float(f["startPosition"])
        after = before + (sz if f["side"] == "B" else -sz)
        t, px = int(f["time"]), float(f["px"])
        tr = live.get(coin)
        if abs(before) > EPS:
            closing = abs(after) < EPS or before * after < 0
            if tr is not None and not closing:
                tr["n_fills"] += 1
                continue
            if closing:
                if tr is None:                       # it opened before the window
                    counts["trips_open_before_window"] = counts.get("trips_open_before_window", 0) + 1
                else:
                    tr["exit_ms"], tr["exit_px"] = t, px
                    tr["n_fills"] += 1
                    trips.append(live.pop(coin))
            elif tr is None:
                continue                             # pre-window trip still going
        if (abs(before) < EPS or before * after < 0) and abs(after) > EPS:
            live[coin] = {"wallet": addr, "coin": coin, "side": 1 if after > 0 else -1,
                          "entry_ms": t, "entry_px": px, "exit_ms": t, "exit_px": px, "n_fills": 1}
    counts["trips_still_open"] = counts.get("trips_still_open", 0) + len(live)
    return trips
