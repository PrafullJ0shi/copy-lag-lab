"""Cluster bootstrap and the preregistered weights."""
from __future__ import annotations
import numpy as np


def cluster_mean_ci(groups: dict[str, list[float]], n_boot: int = 2000, seed: int = 7):
    """Pooled mean per trip with a 95% interval, resampling whole wallets."""
    keys = sorted(groups)
    if not keys:
        return None
    s = np.array([sum(groups[k]) for k in keys])
    n = np.array([len(groups[k]) for k in keys], dtype=float)
    mean = float(s.sum() / n.sum())
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(keys), size=(n_boot, len(keys)))
    boots = s[idx].sum(axis=1) / n[idx].sum(axis=1)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return {"mean": mean, "lo": float(lo), "hi": float(hi), "trips": int(n.sum()), "wallets": len(keys)}


def spearman(a, b):
    if len(a) < 3:
        return None
    ra = np.argsort(np.argsort(a)).astype(float)
    rb = np.argsort(np.argsort(b)).astype(float)
    if ra.std() == 0 or rb.std() == 0:
        return None
    return float(np.corrcoef(ra, rb)[0, 1])


def weights_from(means: dict[str, float], counts: dict[str, int], min_trips: int = 5) -> dict[str, float]:
    """Rank among wallets with a positive mean, scaled to (0, 1]; everyone else 0."""
    ok = sorted((w for w in means if counts.get(w, 0) >= min_trips and means[w] > 0), key=lambda w: means[w])
    out = {w: 0.0 for w in means}
    for rank, w in enumerate(ok, 1):
        out[w] = rank / len(ok)
    return out
