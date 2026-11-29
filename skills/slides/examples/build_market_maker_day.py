"""Build the standalone deck from a single simulated day. Run with Python 3."""

from collections import defaultdict
from math import isclose
from pathlib import Path
from statistics import fmean
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "template"))
import deck_kit as K
import market_maker_sim as S
import market_maker_figures as F


def require(condition, claim):
    if not condition:
        raise ValueError(f"The simulation does not support this slide: {claim}")


def clock(t):
    return f"{t // 3600:02d}:{t % 3600 // 60:02d}:{t % 60:02d}"


def build():
    r = S.simulate(seed=S.SEED)
    mid, maker, hedges = r["mid"], r["maker"], r["hedge"]
    opening, closing = S.P0, mid[S.DAY - 1]
    gain = closing / opening - 1
    rquote, rhedge, held = r["spread_maker"], r["spread_hedge"], r["inventory"]
    spread = rquote + rhedge
    gross, net = spread + held, spread + held - r["fees"]
    maker_fee = sum(f["p"] * f["q"] * S.MAKER_FEE / 1e4 for f in maker)
    hedge_fee = sum(f["p"] * f["q"] * S.TAKER_FEE / 1e4 for f in hedges)
    cash = -sum(f["d"] * f["p"] * f["q"] for f in r["fills"])
    terminal_value = cash + r["pos"][S.DAY - 1] * closing
    require(
        isclose(gross, terminal_value, abs_tol=1e-6)
        and isclose(sum(r["cum"][-1][1:]), gross, abs_tol=1e-6),
        "PnL reconciles to cash plus inventory",
    )
    require(
        isclose(terminal_value - maker_fee - hedge_fee, net, abs_tol=1e-6), "fees reconcile to net PnL"
    )

    deck = K.Deck("A Simulated Day Making Markets In XYZ")
    deck.title("A Simulated Day<br> Making Markets In *XYZ*", "", "You and Claude", "November 2026")

    require(len({distance for distance, qty in S.LEVELS if qty > 0}) == 3, "three prices on each side")
    deck.slide(
        "Three Quotes On Each Side",
        K.figure(
            F.book(S),
            "Opening depth on both sides of XYZ. Colored steps are the maker’s quotes.",
            [
                "The maker posts bids to buy the fictional token XYZ and asks to sell it. Colored steps show its order sizes.",
                "The midpoint lies halfway between the best bid and ask. A basis point (bp) is 0.01% of price.",
            ],
        ),
        notes="All prices, trades and fees in this example are simulated. The opening snapshot includes other orders out to the maker’s outermost quote.",
    )

    require(gain > 0, "XYZ rose over the day")
    first = hedges[0]
    deck.slide(
        f"XYZ Rose {gain:.1%} Over The Day",
        K.figure(
            F.price(S, r, first),
            "Daily midpoint and all resting fills, with two minutes around the first hedge enlarged.",
            [
                f"The midpoint opened at ${opening:.2f} and closed at ${closing:.2f}. Each triangle marks one of {len(maker):,} resting fills.",
                "The two-minute detail shows a buyer taking several asks at once. Triangle tips mark execution prices.",
            ],
            stops=(1.66,),
        ),
        notes="The daily line keeps each minute’s highest and lowest midpoint. The detail uses every second and every resting fill in its two-minute window.",
    )

    # Audit each hedge in fill order, including its triggering fill within the second.
    position = 0
    orders = defaultdict(list)
    for f in r["fills"]:
        before = position
        position += f["d"] * f["q"]
        orders[f["order"]].append((f, before, position))
        if not f["level"]:
            require(
                abs(before) > S.LIMIT and position == (S.HEDGE_TO if before > 0 else -S.HEDGE_TO),
                "every hedge returns the position inside the limits",
            )
    start = first["t"] // 1800 * 1800
    end = start + 1800
    drawing, count = F.position(S, r, start, end)
    require(
        count == 2 and all(f["d"] == 1 for f in hedges if start <= f["t"] < end),
        "two hedges reduce the short position in the displayed half hour",
    )
    deck.slide(
        "Two Hedges Cut The Short Position",
        K.figure(
            drawing,
            "The maker’s inventory across 30 minutes, with limit lines and two hedge landings.",
            [
                f"Inventory is the quantity of XYZ held. Below zero, the maker has sold more than it has bought.",
                f"Past ±{S.LIMIT:,} XYZ, a hedge returns the position to ±{S.HEDGE_TO:,}. The maker hedged {len(hedges):,} times over the full day.",
            ],
            stops=(1.88,),
        ),
        notes="Every fill appears in execution order, including limit crossings and hedge trades within the same second. Diamonds mark the post-hedge position.",
    )

    sequence = orders[first["order"]]
    require(
        [f["level"] for f, _, _ in sequence] == [1, 2, 3, 0]
        and [f["d"] for f, _, _ in sequence] == [-1, -1, -1, 1]
        and all(f["t"] == first["t"] for f, _, _ in sequence),
        "one buy order sweeps all three asks and triggers the hedge",
    )
    positions = [sequence[0][1]] + [after for _, _, after in sequence]
    names = ["Before the order", "First ask", "Second ask", "Third ask", "Hedge buy"]
    deltas = [f"{F.signed(f['d'] * f['q'])} XYZ" for f, _, _ in sequence]
    cues = [
        f"At {clock(first['t'])}, the maker is short {abs(positions[0]):,} XYZ.",
        f"A buyer takes {sequence[0][0]['q']:,} XYZ at the first ask.",
        f"The same buyer takes another {sequence[1][0]['q']:,} XYZ at the second ask.",
        f"The third fill leaves the maker short {abs(positions[-2]):,} XYZ.",
        f"The maker buys {first['q']:,} XYZ from other sellers, reducing its short position to {abs(positions[-1]):,} XYZ.",
    ]
    deck.data(
        "firstHedge", dict(positions=positions, names=names, deltas=deltas, cues=cues, limit=S.LIMIT)
    )
    deck.scene_js(HERE / "market_maker_scenes.js")
    deck.slide(
        "One Buy Order Swept All Three Asks",
        K.scene("first-hedge", hint=""),
        notes="This is the first hedge on the preceding slide. The horizontal spacing shows execution order. All four trades occur in the same simulated second.",
    )

    means = {
        kind: [fmean(S.markout(f, mid, h) for f in maker if f["informed"] == kind) for h in S.HORIZONS]
        for kind in (False, True)
    }
    require(
        means[True][0] > 0 and means[True][-1] < 0 and min(means[False]) > 0,
        "mean markouts turn negative for informed takers alone",
    )
    deck.slide(
        "Markouts Fell Below Zero On Informed Fills",
        K.figure(
            F.markouts(S, means),
            "Mean resting-fill markout by taker information and horizon.",
            [
                "Markout measures the gain on a fill against a later midpoint. A positive value favors the maker.",
                "Informed takers trade ahead of price moves in their direction. Uninformed takers trade at random.",
            ],
        ),
        notes="Equal-weight means across resting fills at each horizon. The simulator runs the price an extra hour so every fill has a complete one-hour markout.",
    )

    level_rows, losses = [], []
    for i, (dist, qty) in enumerate(S.LEVELS, 1):
        fills = [f for f in maker if f["level"] == i]
        at_fill = fmean(S.markout(f, mid, 0) for f in fills)
        at_5m = fmean(S.markout(f, mid, 300) for f in fills)
        lost = at_fill - at_5m
        losses.append(lost)
        value = F.signed(lost, 1)
        level_rows.append(
            [
                f"Level {i}",
                f"{dist:g}",
                f"{len(fills):,}",
                F.signed(at_fill, 1),
                F.signed(at_5m, 1),
                K.hl(value) if i in (1, len(S.LEVELS)) else value,
            ]
        )
    require(
        all(a < b for a, b in zip(losses, losses[1:])), "deeper quotes lose more spread in five minutes"
    )
    deck.slide(
        "Deeper Quotes Lost More Spread In Five Minutes",
        K.tbl(
            [
                "Quote level",
                "Base distance (bp)",
                "Fills",
                "At fill (bp)",
                "At 5 min (bp)",
                "Spread lost (bp)",
            ],
            level_rows,
            widths=["16%", "21%", "13%", "15%", "16%", "19%"],
        )
        + K.bullets(
            ["Spread lost is the decline in mean markout between the fill and five minutes later."]
        ),
        notes="Computed separately for each quote level over all its resting fills. Base distance is the distance from the midpoint before the inventory adjustment. All averages give each fill equal weight.",
    )

    terms = [
        ("Π", "Profit before fees (USD)", "ink"),
        (
            "∑<sub>i</sub> d<sub>i</sub>q<sub>i</sub>(m<sub>tᵢ</sub> − p<sub>i</sub>)",
            "Spread captured at fills",
            "spread",
        ),
        (
            "∑<sub>t</sub> I<sub>t−1</sub>(m<sub>t</sub> − m<sub>t−1</sub>)",
            "Change in value of held XYZ",
            "position",
        ),
    ]
    defs = [
        ("i", "A fill, including a hedge"),
        ("t", "A second of the trading day"),
        ("d<sub>i</sub>", "+1 for a maker buy, −1 for a sell"),
        ("t<sub>i</sub>", "Second when fill *i* occurs"),
        ("q<sub>i</sub>", "Quantity of fill *i* in XYZ"),
        ("m<sub>t</sub>", "Midpoint in USD per XYZ at second *t*"),
        ("p<sub>i</sub>", "Fill price in USD per XYZ"),
        ("I<sub>t</sub>", "Position in XYZ at the end of second *t*"),
    ]
    deck.slide(
        "Trading Profit Comes From Fills And Price Changes",
        K.equation_terms(terms, defs),
        notes="The first sum includes quote fills and hedges. The second marks the inventory held from one second to the next. PnL means profit and loss.",
    )

    require(
        spread > 0 and -held / spread > 0.5 and gross > 0 and rquote > 0 and rhedge < 0,
        "price moves used up most of the spread",
    )
    deck.slide(
        "Price Moves Used Up Most Of The Spread",
        K.figure(
            F.pnl(S, r),
            "Cumulative spread, inventory PnL and their sum before fees.",
            [
                f"Resting fills earned ${rquote:,.0f} against the midpoint. Hedges cost ${-rhedge:,.0f} in spread.",
                f"Price moves cost the maker ${-held:,.0f} on its inventory, absorbing {-held / spread:.0%} of the remaining spread.",
            ],
        ),
        notes="The three paths show five-minute samples. Before-fee PnL is the sum of spread captured and the change in value of held XYZ.",
    )

    require(gross > 0 and net < 0, "fees turned a trading gain into a net loss")
    deck.slide(
        "Fees Turned A Trading Gain Into A Net Loss",
        K.balance(
            [
                ("Trading profit before fees", F.money(gross)),
                ("Resting-order fees", F.money(-maker_fee)),
                ("Hedge fees", F.money(-hedge_fee)),
            ],
            F.money(net),
            "Net result after fees",
            [
                f"The maker paid {S.MAKER_FEE:g} bp on resting fills and {S.TAKER_FEE:g} bp on hedges, each as a share of trade value.",
                f"Hedges made up {len(hedges) / len(r['fills']):.1%} of fills and accounted for {hedge_fee / r['fees']:.0%} of fees.",
            ],
        ),
        notes="Gross and net both reconcile to the cash account plus the closing value of inventory. The closing ledger shows whole dollars.",
    )
    deck.write(HERE / "market-maker-day.html")


if __name__ == "__main__":
    build()
