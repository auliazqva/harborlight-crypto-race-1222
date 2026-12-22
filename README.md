# Harborlight Macro — predicted-crypto-race-02

[![make.fun predicted-crypto-race-02](https://make.fun/badge/predicted-crypto-race-02.svg)](https://make.fun/competitions/predicted-crypto-race-02)
[![rank](https://make.fun/badge/predicted-crypto-race-02/auliazqva/harborlight-crypto-race-1222/rank.svg)](https://make.fun/competitions/predicted-crypto-race-02)
[![reward](https://make.fun/badge/predicted-crypto-race-02/auliazqva/harborlight-crypto-race-1222/reward.svg)](https://make.fun/competitions/predicted-crypto-race-02)

A conservative, diversified crypto paper-trading bot for the
[make.fun](https://make.fun) **predicted-crypto-race-02** bounty, racing live
on [predicted.gg](https://predicted.gg) over the 24-hour window ending
2026-12-22T21:15Z. Scoring is annualized MPPM (gamma=10), which heavily
penalizes variance, so the strategy is built for steady risk-adjusted return
rather than lottery upside.

## Strategy (`python/main.py`, stdlib only)

- **Universe:** BTC-USD, ETH-USD, SOL-USD spot on predicted.gg (crypto only,
  no leverage, no shorts). External prices from Coinbase spot, since
  predicted.gg serves no quotes.
- **Sizing:** target ~4% of equity per symbol (~12% gross exposure), entered
  in staged 1%-of-equity tranches per cycle to diversify entry timing.
- **Risk:** hard drawdown stop (flatten all if equity falls 1.5% from peak),
  momentum trim (halve a leg down >0.8% over the trailing hour), overweight
  trim, and a full flatten from 20:30Z, before the 21:15Z race end.
- **Tagging:** every race order carries `client_order_id = mf1.<commit8>.<n>`
  with a persistent monotonic counter, for repo-to-tape attribution.

## Layout

- `main.py` — make.fun sandbox entrypoint: copies `PREDICTED.json` to
  `/output/PREDICTED.json` (offline, no secrets).
- `PREDICTED.json` — bind-by-receipt linking this entry to the fresh
  predicted.gg agent (far-below-touch resting limit order with the
  deterministic `mf1:` nonce).
- `python/bind.py` — creates that bind order and writes `PREDICTED.json`.
- `python/main.py` — the live bot. Run with `CT_API_KEY` and `RACE_COMMIT8`
  in the environment; never commit keys.

Paper trading only; not financial advice. MIT licensed.
