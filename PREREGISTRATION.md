# Preregistration

Written and committed on 4 December 2026 (IST), before any fill or candle for this study was downloaded. The run is judged against this file. Anything not listed here is untested.

## Question

If you copy a verified Hyperliquid wallet's trades after a delay of 10 seconds, 1 minute, 5 minutes or 15 minutes, how much of the trade return is left after fees and slippage? Does a wallet's copyability measured in one period carry into the next?

## Data

1. **Wallets.** The 1,906 wallets that Herd of Top Traders marks `real_human` (806) or `probable` (1,100) in its fastscan database on 4 December 2026. A fixed random sample of 600 of them is studied: addresses sorted, then `random.Random(20261204).sample(addresses, 600)`. The list is committed as `data/wallets_sample.txt` before any fetch. No wallet is chosen or dropped by its results.
2. **Fills.** Public `userFillsByTime` from the Hyperliquid info API, from the start of the candle window below to the fetch time, paged by time because one call returns at most 2,000 fills.
3. **Prices.** Public `candleSnapshot`, interval 1m, for each coin that appears in a studied trip. The API keeps only about the latest 5,000 one-minute candles (about 3.47 days), so **the study window is the last 3.47 days before the fetch**. This is a hard limit of the data source, not a choice. It means the sample is short and it favours short trades (see Limits).
4. **Venue.** Perpetual contracts only. Spot coins (names starting with `@`) and builder-deployed markets (names with `:`) are dropped and counted.

## Trips

A trip is one wallet, one coin, from a fill that moves the position from 0 to non-zero until the fill that moves it back to 0 (a flip through zero ends one trip and starts the next). Only trips that both open and close inside the window count. Trips already open at the window start, or still open at the fetch, are dropped and counted. Direction is the sign of the first fill. Entry time is the first fill time and exit time is the last fill time of the trip.

## Delay model

The copier sees the wallet's first entry fill and its final exit fill and trades each at a delay `d` after it, for `d` in {0 s (baseline), 10 s, 60 s, 300 s, 900 s}. The copier enters once and exits once with the whole trip, with no scaling-in and no partial exits.

Price at time `t` is a linear interpolation inside the 1-minute candle containing `t`, from the candle open (at the minute start) to the candle close (at the minute end). This is a stand-in for a mid price. It is coarse for `d` = 10 s and 60 s because the data has no tick prices. Any result at 10 s is therefore labelled **approximate**.

Gross return of one trip at delay `d`: `side * (P(t_exit + d) - P(t_entry + d)) / P(t_entry + d)`, with side +1 for long and -1 for short.

## Cost model

Taker fee 4.5 bps per side plus slippage 3 bps per side, so 15 bps round trip, subtracted from every trip at every delay including 0 s. Funding is not modelled (untested). Market impact of large copiers is not modelled (untested).

## Statistics

- **Primary outcome A (pooled curve).** For each delay, the mean net return per trip over all trips of all studied wallets, with a 95% interval from a cluster bootstrap over wallets (2,000 resamples, seed 7).
- **Primary outcome B (does copyability carry over).** Split the window at its midpoint by trip entry time. On the first half, for each wallet with at least 5 trips, compute the mean net return at 60 s. Wallets with a positive value get a weight: their rank among positive wallets scaled to (0, 1]. Wallets with a non-positive value or fewer than 5 trips get weight 0. On the second half, take the wallets with weight above 0 and at least 5 second-half trips, and compute their pooled mean net return at 60 s with the same cluster bootstrap. Compare with the same number for all wallets with at least 5 second-half trips.
- **Secondary.** Spearman rank correlation between first-half and second-half mean net return at 60 s across wallets with at least 5 trips in each half. Per-wallet curves at all delays. Edge retained at delay `d` = gross mean at `d` divided by gross mean at 0 s, reported only for wallets whose 0 s gross mean is positive and that have at least 10 trips in the window.
- **Herd weight.** A wallet's published weight is the one from outcome B, computed on the first half, plus a second file computed on the whole window. The weight is a ranking aid. It is not a claim.

## What counts as a result

- "Copyable at 60 s" for the group is claimed only if outcome B's second-half interval for the weighted wallets has a lower bound above 0. Otherwise the report says no copyable group was found, even if the point estimate is positive.
- Negative numbers are reported as they are.

## Not tested

Funding, scaling-in and partial exits, trips longer than the window, order-book depth, any copier size, any real latency, wallets outside the sample, any window other than the last 3.47 days, any trading with real money. Nothing here is advice.

## Changes after the fact

- 2026-12-04, before any fetch: trips whose exit time plus 900 s falls after the last downloaded candle are dropped and counted, so that every delay is priced on exactly the same trips. This was missing from the text above.
- 2026-12-04, before any result was computed: each wallet with 2,000 or more fills in the window costs several pages of API weight, and the public budget (about 1,200 weight per minute, shared with Herd's own collector) allows about 10 such pages a minute. The full 600 would take about 3 hours. The fetch therefore runs in list order for at most 75 minutes and the study uses the wallets finished by then, the first N of `data/wallets_sample.txt` in file order. N is reported. File order is by address and does not depend on any result.
- 2026-12-04, after the run: the budget limit above did not bind. All 600 wallets finished in about 27 minutes, so the study uses all 600 and the 75-minute cap was not used.
- Any later change is listed here with its date and reason.
