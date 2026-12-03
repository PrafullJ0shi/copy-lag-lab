<p align="center"><picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/banner-dark.png">
<img alt="Copy-Lag Lab: how much of a verified Hyperliquid wallet's edge is left when you copy it late" src="docs/banner-light.png" width="100%">
</picture></p>

<p align="center">
<a href="LICENSE"><img alt="License MIT" src="https://img.shields.io/badge/license-MIT-5D5A53"></a>
<img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-5D5A53">
<img alt="Data: public Hyperliquid info API only" src="https://img.shields.io/badge/data-public%20API%20only-5D5A53">
<a href="PREREGISTRATION.md"><img alt="Preregistered" src="https://img.shields.io/badge/test-preregistered-1B1A18"></a>
<a href="#results"><img alt="Copyable wallets: none found" src="https://img.shields.io/badge/copyable%20wallets-none%20found-A3123A"></a>
</p>

# Copy-Lag Lab

**Copy-Lag Lab measures how much of a wallet's trade return is left if you copy its entries and exits after a delay of 10 seconds, 1 minute, 5 minutes or 15 minutes, after fees and slippage.** It draws a delay-to-edge curve per wallet, ranks wallets by how copyable they are, and writes a weight file that [Herd of Top Traders](https://github.com/PrafullJ0shi/herd-of-top-traders) can use.

It reads public Hyperliquid data only. No keys, no wallet connection, no orders, ever. The test rules were written in [PREREGISTRATION.md](PREREGISTRATION.md) before any data was downloaded.

**The short answer from the first run: no copyable group was found.** After a 15 bps round-trip cost every delay loses money on average, and a wallet's rank in the first half of the window did not carry into the second half. Details below, with the limits.

## How it works

<p align="center"><picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/figures/architecture-dark.png">
<img alt="Six steps: public API, trips, delay model, curve, ranking, Herd weight" src="docs/figures/architecture-light.png" width="100%">
</picture></p>

*Figure 1. Fills and candles come from the public API. A trip is flat to flat on one coin. The delay model prices the copier's entry and exit at the delay, less cost. The weight file is a ranking aid.*

1. **Trips.** Fills of a wallet are grouped into round trips per coin, from flat to flat. A flip through zero ends one trip and starts the next. Trips open before the window or still open at the end are dropped and counted.
2. **Delay model.** The copier enters `d` seconds after the wallet's first entry fill and exits `d` seconds after its last exit fill. Price is read from 1-minute candles, drawn as a straight line from the minute's open to its close.
3. **Cost.** 4.5 bps taker fee and 3 bps slippage per side, 15 bps for the round trip, taken off every trip at every delay, including 0 s.
4. **Curve and ranking.** Mean return per trip at each delay, per wallet and pooled. The first half of the window ranks wallets, the second half tests the ranking.
5. **Weight.** Wallets with a positive first-half net return at 60 s and at least 5 trips get a weight in (0, 1], by rank. Everyone else gets 0.

## Results

First run, fetched 3 December 2026 (UTC). All numbers come from `results/summary.json` and are rebuilt by `copylag analyze`.

| What | Value |
| --- | --- |
| Window | 30 Nov 09:25 to 3 Dec 19:02 UTC (about 3.4 days; the API keeps only the last 5,000 one-minute candles) |
| Wallets asked | 600, a fixed random sample of 1,906 verified wallets from Herd |
| Wallets with fills in the window | 534 |
| Fills read | 357,452 (136,305 not on perps, dropped) |
| Trips closed inside the window | 6,605, of which 6,584 priced (21 too close to the end for the 15 minute delay) |
| Dropped: open before the window / still open | 598 / 669 |
| Wallets with trips | 331; with 5 or more trips 174; with 10 or more 98 |
| Median hold time of a trip | 8.6 minutes |

### Figure 2. Delay to edge, all wallets pooled

<p align="center"><picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/figures/curve-dark.png">
<img alt="Mean return per trip against delay. Gross is near zero, net of 15 bps is between minus 18 and minus 10 bps at every delay." src="docs/figures/curve-light.png" width="720">
</picture></p>

| Delay | Gross, bps per trip (95% interval) | Net of 15 bps (95% interval) |
| --- | --- | --- |
| 0 s | -3.4 (-11.5 to 6.1) | -18.4 (-26.5 to -8.9) |
| 10 s (approximate) | -1.8 (-9.2 to 7.5) | -16.8 (-24.2 to -7.5) |
| 1 min | 2.1 (-4.0 to 10.7) | -12.9 (-19.0 to -4.3) |
| 5 min | 3.5 (-2.5 to 11.5) | -11.5 (-17.5 to -3.5) |
| 15 min | 4.5 (-1.5 to 13.4) | -10.5 (-16.5 to -1.6) |

Intervals come from a bootstrap over wallets (2,000 resamples). Gross return is statistically indistinguishable from zero at every delay. Net return is below zero at every delay, because the cost is much larger than any gross gap. Delay is not what hurts here, cost is. Among the 47 wallets with 10 or more trips and a positive gross mean at 0 s, the median share of that gross mean still there at 60 s is 0.92. That ratio divides two noisy numbers, so read it as "delay did not obviously destroy it", nothing more.

### Figure 3. Does a wallet's copyability carry over?

<p align="center"><picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/figures/carry-dark.png">
<img alt="Scatter of first-half against second-half net return at 60 seconds for 69 wallets. No visible relation." src="docs/figures/carry-light.png" width="560">
</picture></p>

| Test on the second half (net, 60 s delay) | Mean per trip, bps (95% interval) | Trips / wallets |
| --- | --- | --- |
| Wallets with weight above 0 from the first half | -28.4 (-52.9 to 5.2) | 444 / 21 |
| All wallets with 5 or more second-half trips | -13.4 (-19.5 to -6.5) | 3,641 / 107 |
| The same wallets with weight 0 | -11.3 (-16.1 to -5.0) | 3,197 / 86 |

Spearman rank correlation of first-half against second-half net return, 69 wallets with 5 or more trips in each half: **-0.11**. Of the 21 weighted wallets, 8 had a positive net return in the second half. By the rule in the preregistration, a group counts as copyable only if the lower end of its second-half interval is above 0. It is not, so **no copyable group was found.** The weighted group did worse than the rest, which is what chance looks like when the sample is this small, and not a finding about those wallets.

## Limits

- **Short window.** About 3.4 days, set by the API. Wallets that hold trades longer than that are not in the sample. The trips that count are short ones (median 8.6 minutes), so these results say nothing about swing traders.
- **Coarse prices.** Prices between candle open and close are a straight-line guess. The 10 s column is approximate.
- **Not tested:** funding, scaling in and out, partial exits, order book depth, copier size, real latency, a longer window, other wallets, any trade with real money.
- The 15 bps cost is an assumption. A maker-only copier would pay less and would not be filled the same way.
- One run, one window. A different 3.4 days could give a different answer.

This is research, not advice. See the second half of [PREREGISTRATION.md](PREREGISTRATION.md) for the exact rules and the dated changes.

## Quickstart

```bash
git clone https://github.com/PrafullJ0shi/copy-lag-lab.git
cd copy-lag-lab
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q                   # 10 tests, about 2 s
copylag analyze             # rebuilds every result from the committed trips and candles, about 2 s
```

Fetch fresh data (read-only, public API, about 35 minutes for all 600 wallets because the API limits how fast fills can be paged; `copylag run --root ../clab-full` does the full sample):

```bash
copylag run --limit 20 --root ../clab-small   # a small run, a few minutes, written outside this repo
```

A run in this folder overwrites `results/` and reuses cached candles, so give it a fresh `--root` (the folder is created if missing). Fresh data moves the window, so results will differ from the ones above.

## Output files

| File | What it holds |
| --- | --- |
| `results/trips.csv` | every closed trip |
| `results/curves.csv` | per wallet: trips, gross and net mean return at each delay, share retained |
| `results/ranking.csv` | per wallet: first-half and whole-window net at 60 s, weights, second-half net |
| `results/herd_weights.json` | weights in (0, 1] for wallets with a positive result, first-half and full-window |
| `results/summary.json` | every number in this README |
| `results/fetch.json` | what was fetched and what was dropped |

## Using the weights in Herd

`herd_weights.json` maps a wallet address to a weight. A wallet missing from the file has weight 0. Herd should treat it as a tie-breaker between wallets it already counts, not as a signal, until a longer window shows a group that passes the preregistered rule. Today it does not.

## Repo

- `DESIGN.md`: look and type rules, written first.
- `PREREGISTRATION.md`: the test, written before the data.
- `src/copylag/`: `api.py` (public calls), `trips.py`, `delay.py`, `stats.py`, `pipeline.py`, `cli.py`.
- `scripts/`: figure builders. Handwritten notes in the figures are rendered with [Ductus](https://github.com/PrafullJ0shi/ductus), and only the finished images in `docs/hand/` are in the repo.

MIT licence. Part of a side-quest sprint next to [Herd of Top Traders](https://github.com/PrafullJ0shi/herd-of-top-traders).
