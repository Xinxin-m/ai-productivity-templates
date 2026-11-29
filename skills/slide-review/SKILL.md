---
name: slide-review
description: >-
  Review how a slide deck is made: a fresh-reader pass before a human sees it, then a style checklist (rules S1-S18) with a headless-browser checker for overflow, font size and contrast.
---

# Slide review

Two passes over a built deck. The author cannot see what a cold reader sees, and cannot measure pixels by eye, so
the review is done by something other than the author. Every finding cites a rule ID from
[references/rules.md](references/rules.md) (S1 to S18).

| Pass | When | Who | Scope |
|---|---|---|---|
| 1. Fresh reader | After the build, before the human sees the deck | A reader with no context (a new agent session or a colleague) | Language, titles, order, undefined terms: S1 to S5 |
| 2. Style checklist | After the human has the deck (or before, if time allows) | The mechanical checker plus a reviewer who looks at every slide image | Layout, sizes, contrast, exhibits, charts, equations, animation: S6 to S18 |

Open the deck for the human as soon as it is built, say a review is running, and refresh the same file when the
fixes are in. One round per pass per delivery; the reviewer rechecks only the fixed slides.

## Pass 1: the fresh reader

The brief carries facts only: the path of the built deck, the audience, and the path of `references/rules.md`.
Do not give the reader the conversation, your intent, or your opinion of the deck; context would make it not fresh.

The reader works in four steps and writes each down:

1. Read the slide titles alone, in order, and write the argument they tell in one paragraph. If a title is a label
   ("Results"), or the paragraph does not hold together, that is the finding.
2. Restate each slide's message in one sentence. Mark every slide it cannot restate.
3. List every term, symbol, abbreviation and group name that is not defined on its slide or an earlier one (S5).
4. Quote every sentence it had to read twice, with a rewrite (S1).

It reports against S1 to S5 only. It does not rebuild the deck or judge layout.

## Pass 2: the style checklist

1. Run the mechanical checker:

   ```bash
   python3 scripts/check_deck.py path/to/deck.html --out checker-output.md
   ```

   It needs Python 3 and `pip install playwright && playwright install chromium`. It opens the deck at 1280 x 776
   (stage scale 1) in light and dark with reduced motion, visits every slide, and measures:

   | Rule | Measured |
   |---|---|
   | S2 | words in each title |
   | S6 | elements leaving the slide, text wider than its box, clipped content, labels colliding inside an SVG |
   | S7 | the drawn size of every text node, SVG text included; nothing under 16 px |
   | S8 | contrast of every text node against its background (4.5:1, 3:1 for large text), both themes |
   | S9 | exhibits per slide (figure, table, equation, scene) |
   | S10, S11 | axis titles, a name next to each line, a unit in axis titles |
   | S12 | each equation variable has a definition under the equation |
   | S13 | bullet count and length |
   | S15 | every scene is in its end state under reduced motion and shows its caption there |
   | S17 | empty band under the content on a non-centered slide |
   | S18 | at 390 px the stage is fully visible and the controls do not cover it |

   The exit code is 1 when a measured rule fails. It expects the markup that `slides/template/deck_kit.py` writes
   (`section.slide`, `h2.title`, `.exhibit`, `.eqbox`, `.defs`, `[data-scene]`); for another deck builder, adapt the
   selectors at the top of `MEASURE_JS`.

2. A reviewer opens a screenshot of every slide (desktop and phone, light and dark; for a scene, the end of each step
   and one frame mid-step) and checks the reader rules the script cannot: S1 to S5 again on the final text, S10 and
   S11 meaning, S13 echo, S14 color meaning, S15 one idea per step, S16 nothing the speaker will not say, S17.
   Reading the slide's HTML or the checker output alone does not count as looking at the slide.

3. Merge both into one checklist (below).

## Output format

- **First line: the verdict** ("ready", "ready after the fixes below", "needs restructuring").
- **A checklist of S1 to S18**, one line each: `pass`, `fail` or `n/a`.
- **Each fail:** Where (slide number and title, or all slides), Quote (the exact text or measurement), Rule (the ID),
  Rewrite or Fix (the exact replacement). A fail without a quote and a fix cannot be applied.
- **Rank fails** by cost to the argument: wrong or unsupported claims first, then story and order, undefined terms,
  titles, and layout last. A defect that repeats is one fail listing every place.
- **At most three suggestions of the reviewer's own**, labeled as such and outside the checklist. Close with what was
  read and what was not checked.

A worked output is `examples/review-of-example-deck.md`.

## What the author does

- Check each fail against the slide and the rule: a reviewer can be wrong. Fix every confirmed fail everywhere it
  occurs, rebuild once, and have the reviewer recheck the changed slides.
- Do not change the order or numbering of slides the human has already seen without saying so; propose it instead.
- A rule that fails twice needs a check, not more prose: add it to `check_deck.py` if it can be measured, otherwise
  sharpen its wording in `references/rules.md` with an example pair.
