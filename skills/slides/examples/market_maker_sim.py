"""One simulated trading day of a market maker in a fictional token, XYZ. Python 3 standard library only.

Every number in the example deck comes from simulate() below. The model is made up; it is not fitted to any market.

The market
- The midpoint m_t moves every second: a random walk plus the price impact of informed takers.
- Takers arrive at random (more often in two busy sessions). A taker sells into bids or buys from asks.
  An informed taker knows where the price is going: after it trades, the midpoint drifts J bps its way over
  about two minutes. An uninformed taker trades at random and moves nothing.
- Other makers rest orders at fixed distances from the midpoint; a taker sweeps the merged book in price order.

The market maker
- Rests three bid levels and three ask levels around the midpoint, skewed against its position: when long, it
  lowers both sides so that its ask fills more and its bid less.
- When the position passes LIMIT, it crosses the spread with a taker order (a hedge) back to HEDGE_TO.
- Pays a fee on every fill: MAKER_FEE bps of notional on resting fills, TAKER_FEE bps on hedges.

PnL identity used in the deck (marked to the midpoint, fees kept apart):
    PnL = sum_i d_i q_i (m_{t_i} - p_i)  +  sum_t I_{t-1} (m_t - m_{t-1})
          spread captured at each fill      position marked to the midpoint
with d_i = +1 when the maker buys and -1 when it sells, q_i the size, p_i the fill price, I_t the position.
"""
import math
import random

SEED = 4
DAY = 86_400                      # seconds
P0 = 20.00                        # opening midpoint, USD
SIGMA = 0.35                      # random-walk volatility, bps per square-root second (scaled by activity)
TAKERS_PER_SEC = 1 / 26           # base arrival rate of taker orders
P_INFORMED = 0.35                 # share of taker orders that are informed
J, TAU = 7.0, 90.0                # informed impact (bps) and its time constant (s)
LEVELS = [(3.0, 120), (5.0, 200), (8.0, 300)]           # maker quote levels: bps from the midpoint, size in XYZ
OTHERS = [(3.5, 150), (6.0, 250), (10.0, 600), (15.0, 1500)]  # the rest of the book, each side
SKEW = 0.6                        # bps the maker shifts its quotes per 1,000 XYZ of position
LIMIT, HEDGE_TO = 800, 300        # hedge when |position| > LIMIT, back to HEDGE_TO
MAKER_FEE, TAKER_FEE = 0.2, 3.5   # bps of notional, paid
HORIZONS = [1, 2, 5, 10, 30, 60, 120, 300, 600, 1800, 3600]   # markout horizons, seconds


def activity(s):
    """Relative trading activity over the day: a morning and an afternoon session."""
    h = s / 3600
    return 0.55 + 0.9 * math.exp(-((h - 9.5) / 2.2) ** 2) + 1.3 * math.exp(-((h - 15.5) / 2.0) ** 2)


def simulate(seed=SEED):
    rng = random.Random(seed)
    mid = [0.0] * (DAY + HORIZONS[-1] + 1)       # midpoint per second (extra hour so every markout exists)
    pos = [0] * (DAY + 1)                         # position at the end of each second
    fills = []                                    # dicts: t, d, q, p, m, level (1..3 or 0 = hedge), informed
    m, I, pending = P0, 0, 0.0
    order = 0
    decay = 1 - math.exp(-1 / TAU)
    for s in range(len(mid)):
        a = activity(min(s, DAY - 1))
        realized = pending * decay
        pending -= realized
        m *= math.exp((SIGMA * math.sqrt(a) * rng.gauss(0, 1) + realized) / 1e4)
        mid[s] = m
        if s >= DAY:
            continue
        # taker orders in this second
        n = 0
        lam = TAKERS_PER_SEC * a
        while rng.random() < lam / (1 + n):        # at most a few per second
            n += 1
            order += 1
            informed = rng.random() < P_INFORMED
            side = rng.choice((1, -1))             # +1: taker buys (hits asks, maker sells); -1: taker sells
            size = rng.lognormvariate(math.log(260 if informed else 110), 0.8)
            skew = SKEW * I / 1000                 # long position: quotes move down
            book = [(lv - side * skew, qty, k + 1) for k, (lv, qty) in enumerate(LEVELS)]
            book = [(max(0.5, b), q, k) for b, q, k in book] + [(b, q, 0) for b, q in OTHERS]
            book.sort(key=lambda x: (x[0], x[2] == 0))
            left = size
            for dist, qty, k in book:
                if left <= 0:
                    break
                take = min(left, qty)
                left -= take
                if k:                              # our level: the maker trades the other side
                    d = -side
                    p = m * (1 + side * dist / 1e4)
                    q = round(take)
                    if q:
                        fills.append(dict(t=s, order=order, d=d, q=q, p=p, m=m, level=k, informed=informed))
                        I += d * q
            if informed:
                pending += side * J
            if abs(I) > LIMIT:                     # hedge with a taker order through the others' book
                d = -1 if I > 0 else 1
                q, left, cost = abs(I) - HEDGE_TO, abs(I) - HEDGE_TO, 0.0
                for dist, qty in OTHERS:
                    take = min(left, qty)
                    cost += take * dist
                    left -= take
                    if left <= 0:
                        break
                p = m * (1 + d * (cost / q + 0.5) / 1e4)
                fills.append(dict(t=s, order=order, d=d, q=q, p=p, m=m, level=0, informed=False))
                I += d * q
        pos[s] = I

    # PnL pieces
    maker = [f for f in fills if f["level"]]
    hedge = [f for f in fills if not f["level"]]
    spread_maker = sum(f["d"] * f["q"] * (f["m"] - f["p"]) for f in maker)
    spread_hedge = sum(f["d"] * f["q"] * (f["m"] - f["p"]) for f in hedge)
    inv = 0.0
    cum = []                                       # every 300 s: cumulative spread (both kinds), position PnL
    sp_by_t = {}
    for f in fills:
        sp_by_t[f["t"]] = sp_by_t.get(f["t"], 0.0) + f["d"] * f["q"] * (f["m"] - f["p"])
    sp_cum = sp_by_t.get(0, 0.0)
    for s in range(1, DAY + 1):
        inv += pos[s - 1] * (mid[s] - mid[s - 1]) if s < DAY else 0.0
        sp_cum += sp_by_t.get(s, 0.0)
        if s % 300 == 0:
            cum.append((s, sp_cum, inv))
    fees = sum(f["q"] * f["p"] * (MAKER_FEE if f["level"] else TAKER_FEE) / 1e4 for f in fills)
    return dict(mid=mid, pos=pos, fills=fills, maker=maker, hedge=hedge, spread_maker=spread_maker,
                spread_hedge=spread_hedge, inventory=inv, fees=fees, cum=cum)


def markout(f, mid, h):
    """Markout of fill f at horizon h seconds, in bps: positive when the midpoint moved the maker's way."""
    return f["d"] * (mid[f["t"] + h] - f["p"]) / f["p"] * 1e4


def mean_ci(xs):
    """Mean and the half-width of its 95% confidence interval."""
    n = len(xs)
    mu = sum(xs) / n
    if n < 2:
        return mu, 0.0
    sd = math.sqrt(sum((x - mu) ** 2 for x in xs) / (n - 1))
    return mu, 1.96 * sd / math.sqrt(n)


if __name__ == "__main__":
    r = simulate()
    mid = r["mid"]
    print(f"close {mid[DAY - 1]:.3f}  range {min(mid[:DAY]):.3f}-{max(mid[:DAY]):.3f}")
    print(f"maker fills {len(r['maker'])}  hedges {len(r['hedge'])}  notional {sum(f['q'] * f['p'] for f in r['fills']) / 1e6:.2f} M")
    print(f"spread maker {r['spread_maker']:.0f}  spread hedge {r['spread_hedge']:.0f}  inventory {r['inventory']:.0f}  fees {r['fees']:.0f}")
    print(f"total before fees {r['spread_maker'] + r['spread_hedge'] + r['inventory']:.0f}  max |pos| {max(abs(x) for x in r['pos'])}")
    for name, fs in (("maker", r["maker"]), ("hedge", r["hedge"])):
        print(name, " ".join(f"{h}s:{mean_ci([markout(f, mid, h) for f in fs])[0]:+.2f}±{mean_ci([markout(f, mid, h) for f in fs])[1]:.2f}" for h in HORIZONS))
    for k in (1, 2, 3):
        fs = [f for f in r["maker"] if f["level"] == k]
        print(k, len(fs), f"{mean_ci([markout(f, mid, 0) for f in fs])[0]:+.2f}", f"{mean_ci([markout(f, mid, 300) for f in fs])[0]:+.2f}", f"{mean_ci([markout(f, mid, 3600) for f in fs])[0]:+.2f}")
