# Review of Market Maker Day

[Market Maker Day](../../slides/examples/market-maker-day.html) follows a simulated day of quoting, fills, hedges and markouts. This worked example shows the checker output. A fresh reader completes the checks marked “reader” by restating each slide and checking the sequence against the presentation.

Run the checker from the repository root.

```bash
python3 skills/slide-review/scripts/check_deck.py skills/slides/examples/market-maker-day.html
```

## Mechanical check of market-maker-day.html

Browser: headless Chromium, 1280 x 776 (scale 1) light and dark, reduced motion; phone 390 x 844 (stage scale 0.30). 10 slides. Smallest text drawn: 16.0 px.

Verdict: ready

## Checklist

- S1 Plain language: reader (not measured)
- S2 The title states the finding: pass
- S3 One question per slide: reader (not measured)
- S4 Order tells the story: reader (not measured)
- S5 Terms and symbols are defined on first use: reader (not measured)
- S6 Nothing overflows or collides: pass
- S7 Font sizes: pass
- S8 Contrast: pass
- S9 One exhibit per slide: pass
- S10 Charts label themselves: pass
- S11 Units everywhere: pass
- S12 Equation variables are defined: pass
- S13 Few, short bullets: pass
- S14 Color keeps its meaning: reader (not measured)
- S15 Animation shows change, one idea at a time, and ends readable: pass
- S16 Nothing renders that the speaker will not say: reader (not measured)
- S17 The slide uses its height: pass
- S18 The deck fits a phone: pass

## Fails

None.

## Slide titles read alone

1. A Simulated Day Making Markets In XYZ
2. Three Quotes On Each Side
3. XYZ Rose 2.7% Over The Day
4. Two Hedges Cut The Short Position
5. One Buy Order Swept All Three Asks
6. Markouts Fell Below Zero On Informed Fills
7. Deeper Quotes Lost More Spread In Five Minutes
8. Trading Profit Comes From Fills And Price Changes
9. Price Moves Used Up Most Of The Spread
10. Fees Turned A Trading Gain Into A Net Loss
