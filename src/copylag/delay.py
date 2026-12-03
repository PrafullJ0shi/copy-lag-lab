"""Price a delayed copy of a trip from 1-minute candles."""
from __future__ import annotations
import numpy as np

DELAYS_S = [0, 10, 60, 300, 900]
FEE_BPS = 4.5            # taker fee per side
SLIP_BPS = 3.0           # assumed slippage per side
ROUND_TRIP = 2 * (FEE_BPS + SLIP_BPS) / 1e4


class Tape:
    """Piecewise-linear price from candle open (minute start) to close (minute end)."""

    def __init__(self, candles: list[dict]):
        rows = sorted(candles, key=lambda c: c["t"])
        self.t0 = np.array([c["t"] for c in rows], dtype=np.int64)
        self.open = np.array([float(c["o"]) for c in rows])
        self.close = np.array([float(c["c"]) for c in rows])
        self.end_ms = int(self.t0[-1]) + 60_000 if len(rows) else 0
        self.start_ms = int(self.t0[0]) if len(rows) else 0

    def covers(self, t_ms: int) -> bool:
        return self.start_ms <= t_ms < self.end_ms

    def price(self, t_ms: int) -> float:
        i = int(np.searchsorted(self.t0, t_ms, side="right")) - 1
        if i < 0 or t_ms >= self.end_ms:
            raise ValueError("time outside candle window")
        frac = min(max((t_ms - int(self.t0[i])) / 60_000, 0.0), 1.0)
        return float(self.open[i] + frac * (self.close[i] - self.open[i]))


def trip_returns(trip: dict, tape: Tape, delays=DELAYS_S) -> dict[int, float] | None:
    """Gross return per delay, or None when the tape cannot price every delay."""
    last = max(delays) * 1000
    if not (tape.covers(trip["entry_ms"]) and tape.covers(trip["exit_ms"] + last)):
        return None
    out = {}
    for d in delays:
        pe = tape.price(trip["entry_ms"] + d * 1000)
        px = tape.price(trip["exit_ms"] + d * 1000)
        out[d] = trip["side"] * (px - pe) / pe
    return out
