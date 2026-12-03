"""Read-only calls to the public Hyperliquid info API. No keys, no orders."""
from __future__ import annotations
import gzip, json, time
from pathlib import Path
import requests

URL = "https://api.hyperliquid.xyz/info"
MIN_GAP_S = 2.0          # about 30 calls a minute, well under the public weight budget
_last = [0.0]


def post(body: dict, tries: int = 6):
    for k in range(tries):
        wait = MIN_GAP_S - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            r = requests.post(URL, json=body, timeout=30)
        except requests.RequestException:
            time.sleep(5 * (k + 1))
            continue
        if r.status_code == 200:
            return r.json()
        time.sleep(15 * (k + 1))      # 429 or a server error: back off
    raise RuntimeError(f"info API failed for {body.get('type')}")


def perp_names() -> set[str]:
    meta = post({"type": "meta"})
    return {u["name"] for u in meta["universe"]}


def candles(coin: str, start_ms: int, end_ms: int) -> list[dict]:
    return post({"type": "candleSnapshot",
                 "req": {"coin": coin, "interval": "1m", "startTime": start_ms, "endTime": end_ms}})


def fills(addr: str, start_ms: int, end_ms: int) -> list[dict]:
    """All fills in [start, end], paged by time because one call returns at most 2000."""
    out, seen, cur = [], set(), start_ms
    while True:
        page = post({"type": "userFillsByTime", "user": addr, "startTime": cur, "endTime": end_ms})
        new = [f for f in page if (f["tid"], f["oid"]) not in seen]
        for f in new:
            seen.add((f["tid"], f["oid"]))
        out += new
        if len(page) < 2000 or not new:
            break
        cur = max(f["time"] for f in page)
    return sorted(out, key=lambda f: (f["time"], f["tid"]))


def save_gz(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt") as fh:
        json.dump(obj, fh)


def load_gz(path: Path):
    with gzip.open(path, "rt") as fh:
        return json.load(fh)
