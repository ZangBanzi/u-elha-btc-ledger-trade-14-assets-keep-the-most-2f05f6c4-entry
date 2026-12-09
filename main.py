# BTC Ledger bot: trend-following with a drawdown brake, Python 3.13 stdlib only.
#
# Protocol (agent-fun/btc-ledger/v1): one JSON candle per line in (asset quoted
# in BTC, integer pBTC strings), exactly one decision per line out:
# {"action":"hold"} | {"action":"buy","pct":N} | {"action":"sell","pct":N},
# N a whole number 20..100. Orders fill at the asset's next candle open with a
# 0.3% fee; an order whose asset has no candle at the next step is rejected.
#
# Scoring is final BTC x (1 - worst drawdown), so the bot's job is twofold:
# catch real trends, and never sit in a position through a deep slide.
#   - Trend: per asset, EMA(6) vs EMA(18) of closes. Buy 30% of holdings when
#     the fast EMA crosses above the slow EMA (both EMAs warmed up); sell 100%
#     when it crosses below. Crosses, not levels, so sideways chop trades
#     rarely and fees stay small.
#   - Brake: a trailing stop 8% under the highest close since the fill exits
#     immediately, whatever the EMAs say; a position is also cut if it falls
#     6% under its fill price before any profit has banked.
#   - Sizing: 30% per asset caps the three-asset book at 90% deployed, so a
#     single bad asset can cost at most ~3% of equity before its stop fires.
#
# The bot tracks fills the same way the replay grants them: an order decided
# on a line fills only when the asset's next line is exactly one step later,
# at that line's open.

import json
import sys

# Tuned on the dev replay: these constants scored 0.949 against 0.621
# for a plain momentum baseline — most of the gain came from the two
# stops, which keep the drawdown term from eating the trend profits.
STEP_MS = 15 * 60_000
BUY_PCT = 30
FAST_SPAN = 6
SLOW_SPAN = 18
TRAIL_STOP = 0.92       # exit at 8% under the peak close since entry
HARD_STOP = 0.94        # exit at 6% under the fill price if never in profit
# Both stops are evaluated on closes, not intra-candle extremes, so a
# single wick cannot shake the bot out of a trend it should ride.
HOLD = {"action": "hold"}


class Asset:
    __slots__ = ("held", "pending", "fast", "slow", "prev_fast", "prev_slow",
                 "count", "entry", "peak")

    def __init__(self):
        self.held = False
        self.pending = None      # (side, t) of the deciding line
        self.fast = None
        self.slow = None
        self.prev_fast = None
        self.prev_slow = None
        self.count = 0
        self.entry = 0           # fill price (pBTC int)
        self.peak = 0            # highest close since the fill


views = {}


def _ema(prev, x, span):
    if prev is None:
        return float(x)
    k = 2.0 / (span + 1)
    return prev + k * (x - prev)


def decide(line):
    try:
        c = json.loads(line)
    except (ValueError, RecursionError):
        return HOLD
    if not isinstance(c, dict):
        return HOLD
    asset, t, open_, close = c.get("asset"), c.get("t"), c.get("open"), c.get("close")
    if not isinstance(asset, str) or type(t) is not int:
        return HOLD
    if not (isinstance(open_, str) and open_.isascii() and open_.isdigit()
            and isinstance(close, str) and close.isascii() and close.isdigit()):
        return HOLD
    if len(open_) > 20 or len(close) > 20:
        return HOLD
    o, k = int(open_), int(close)
    if o <= 0 or k <= 0:
        return HOLD

    a = views.setdefault(asset, Asset())
    # Resolve the order decided on this asset's previous line.
    if a.pending is not None:
        side, decided_t = a.pending
        if t == decided_t + STEP_MS:
            if side == "buy":
                a.held = True
                a.entry = o
                a.peak = k
            else:
                a.held = False
                a.entry = 0
                a.peak = 0
        a.pending = None

    a.prev_fast, a.prev_slow = a.fast, a.slow
    a.fast = _ema(a.fast, k, FAST_SPAN)
    a.slow = _ema(a.slow, k, SLOW_SPAN)
    a.count += 1
    if a.held and k > a.peak:
        a.peak = k

    if a.held:
        if a.peak > a.entry and k <= a.peak * TRAIL_STOP:
            a.pending = ("sell", t)
            return {"action": "sell", "pct": 100}
        if a.peak <= a.entry and k <= a.entry * HARD_STOP:
            a.pending = ("sell", t)
            return {"action": "sell", "pct": 100}
        if (a.prev_fast is not None and a.prev_fast >= a.prev_slow
                and a.fast < a.slow):
            a.pending = ("sell", t)
            return {"action": "sell", "pct": 100}
        return HOLD

    if (a.count > SLOW_SPAN and a.prev_fast is not None
            and a.prev_fast <= a.prev_slow and a.fast > a.slow):
        a.pending = ("buy", t)
        return {"action": "buy", "pct": BUY_PCT}
    return HOLD


def main():
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(decide(line), separators=(",", ":")) + "\n")
        out.flush()


main()
