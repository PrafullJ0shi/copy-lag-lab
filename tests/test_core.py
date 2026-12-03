import json
from copylag.trips import build_trips
from copylag.delay import Tape, trip_returns, ROUND_TRIP
from copylag.stats import cluster_mean_ci, weights_from, spearman

PERPS = {"BTC", "ETH"}


def fill(t, side, sz, start, px, coin="BTC", tid=None):
    return {"coin": coin, "px": str(px), "sz": str(sz), "side": side, "time": t,
            "startPosition": str(start), "tid": tid or t, "oid": t}


def test_simple_round_trip():
    c = {}
    tr = build_trips("w", [fill(1000, "B", 1, 0, 100), fill(9000, "A", 1, 1, 110)], PERPS, c)
    assert len(tr) == 1 and tr[0]["side"] == 1 and tr[0]["entry_ms"] == 1000 and tr[0]["exit_ms"] == 9000


def test_add_and_partial_close_stay_one_trip():
    f = [fill(1, "A", 1, 0, 100), fill(2, "A", 1, -1, 101), fill(3, "B", 1, -2, 99), fill(4, "B", 1, -1, 98)]
    tr = build_trips("w", f, PERPS, {})
    assert len(tr) == 1 and tr[0]["side"] == -1 and tr[0]["n_fills"] == 4 and tr[0]["exit_ms"] == 4


def test_flip_ends_one_and_starts_next():
    c = {}
    f = [fill(1, "B", 1, 0, 100), fill(2, "A", 3, 1, 101), fill(3, "B", 2, -2, 99)]
    tr = build_trips("w", f, PERPS, c)
    assert len(tr) == 2 and tr[0]["side"] == 1 and tr[1]["side"] == -1 and tr[1]["entry_ms"] == 2
    assert c.get("trips_still_open", 0) == 0


def test_pre_window_and_open_trips_are_dropped_and_counted():
    c = {}
    f = [fill(1, "A", 2, 2, 100), fill(5, "B", 1, 0, 100, coin="ETH")]
    tr = build_trips("w", f, PERPS, c)
    assert tr == [] and c["trips_open_before_window"] == 1 and c["trips_still_open"] == 1


def test_spot_is_ignored():
    c = {}
    assert build_trips("w", [fill(1, "B", 1, 0, 1, coin="@107")], PERPS, c) == [] and c["fills_not_perp"] == 1


def candles(prices, t0=0):
    return [{"t": t0 + i * 60000, "o": prices[i], "c": prices[i + 1]} for i in range(len(prices) - 1)]


def test_tape_interpolates():
    tp = Tape(candles([100, 110, 120]))
    assert tp.price(0) == 100 and abs(tp.price(30000) - 105) < 1e-9 and abs(tp.price(60000) - 110) < 1e-9


def test_delay_loses_edge_on_a_ramp():
    # price rises 1 per 6 s; a long held 10 minutes gains the same at any delay on a straight ramp
    prices = [100 + i * 10 for i in range(40)]
    tp = Tape(candles(prices))
    r = trip_returns({"side": 1, "entry_ms": 60000, "exit_ms": 660000}, tp)
    assert r[0] > r[900] > 0          # same dollars gained, larger entry price later
    assert trip_returns({"side": 1, "entry_ms": 60000, "exit_ms": 60000 * 38}, tp) is None


def test_short_side_sign():
    tp = Tape(candles([100, 90, 80, 70, 60, 50] * 5))
    r = trip_returns({"side": -1, "entry_ms": 0, "exit_ms": 60000}, tp, delays=[0])
    assert r[0] > 0


def test_cluster_ci_and_weights():
    g = {"a": [0.01, 0.02], "b": [-0.01], "c": [0.0, 0.0, 0.03]}
    r = cluster_mean_ci(g, n_boot=200)
    assert r["trips"] == 6 and r["lo"] <= r["mean"] <= r["hi"]
    w = weights_from({"a": 0.02, "b": -0.01, "c": 0.01, "d": 0.5}, {"a": 5, "b": 9, "c": 5, "d": 2})
    assert w == {"a": 1.0, "b": 0.0, "c": 0.5, "d": 0.0}
    assert spearman([1, 2, 3, 4], [10, 20, 30, 40]) == 1.0
    assert ROUND_TRIP == 0.0015


def test_committed_run_reproduces(tmp_path):
    """The committed trips and candles give back the committed summary."""
    from pathlib import Path
    from copylag import pipeline
    root = Path(__file__).resolve().parents[1]
    s = pipeline.analyze(root, out=tmp_path)
    want = json.loads((root / "results" / "summary.json").read_text())
    assert s["trips_priced"] == want["trips_priced"]
    assert abs(s["outcome_B"]["weighted"]["mean"] - want["outcome_B"]["weighted"]["mean"]) < 1e-12
