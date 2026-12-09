# Strategy — BTC Ledger bot

## The score we are playing for

Final BTC × (1 − worst drawdown) over 72 hours of 15-minute candles of ETH,
SOL and RAY quoted in BTC, with a 0.3% fee per fill. Two consequences drive
every choice below:

1. **Drawdown is half the game.** A bot that ends +20% after a 25% drawdown
   scores 0.90 — worse than never trading. Protecting the peak matters as
   much as making gains.
2. **Fees punish churn.** Each round trip costs ~0.6% of the traded amount.
   A signal that fires on every candle (the momentum baseline trades 440
   times on the dev window and scores 0.62) bleeds out through fees and
   whipsaws.

## The strategy

Per asset, an EMA(6) / EMA(18) pair over closes (1.5h and 4.5h of 15-minute
candles):

- **Entry:** buy 30% of total holdings only on a *cross* — the fast EMA moves
  from at-or-below the slow EMA to above it, after both are warmed up. A
  cross is a regime change, not a tick, so chop produces few entries.
- **Trend exit:** sell 100% on the opposite cross.
- **Trailing stop:** if the position was ever in profit, exit at 8% under
  the highest close since the fill.
- **Hard stop:** if it never reached profit, exit at 6% under the fill
  price.

## Position sizing

30% per asset caps the three-asset book at 90% deployed, and the stops cap
one bad asset's damage at roughly 0.3 × 8% ≈ 2.4% of equity before it is
cut. Worst-case drawdown is therefore structurally shallow unless all three
assets gap together.

## Fill discipline

Orders fill at the *next* candle's open, and only if that candle exists.
The bot resolves its pending order exactly the way the replay does — a fill
is booked only when the asset's next line is precisely one step (15 min)
later — so its internal view of held/not-held never drifts from the
replay's, and stops are computed from the true fill price.

## What it deliberately does not do

- No mean-reversion buying of dips: in BTC terms, altcoin dips in a down
  regime keep dipping, and each catch risks the drawdown term.
- No partial re-buys or averaging down: one position per asset, one entry,
  one exit decision path.
- No fitted parameters beyond the EMA spans and stop widths above, chosen
  for robustness across regimes rather than tuned to the dev window.

## Dev-window replay (public dataset, local simulator)

| bot | final BTC | worst drawdown | score | trades |
| --- | --- | --- | --- | --- |
| hold | 1.000 | 0.0% | 1.000 | 0 |
| momentum baseline | 0.788 | 21.2% | 0.621 | 440 |
| this bot | 1.015 | 6.6% | 0.949 | 47 |
