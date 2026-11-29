# Page and words

The order of a report page and the rules for its text. The look is in `theme.md`; tables and
equations in `tables-and-equations.md`.

## Header

- **Eyebrow:** topic and the result date in small caps or small muted type. The date is when
  the result was computed, never the date of a wording or layout edit.
- **Title (`h1`):** the question the page answers, in plain words. "Where are market-maker PnL
  and volume concentrated?" tells the reader what the page is for; "PnL analysis" does not.
- **Sample line:** units, window and source in one line of muted type under the title. When
  a selector changes the sample, the line updates.
- **Top-level controls** (market, window, cohort) sit in the header when they apply to the
  whole page.

## Verdict

- One to three bullets, in a block with a single accent rule on the left. A reader who stops
  here has the result.
- Each bullet is a claim with its contrast and the one or two numbers it rests on: "The top
  10 wallets earned 41% of positive PnL; 8 of them are in the top equity decile."
- Include the main limit or null. A null answer is stated as the answer.
- Bold the claim, not the number.
- When a selector changes the sample, either recompute the verdict for that sample or keep
  it fixed and say which sample it describes.

## KPI line

- Three to five numbers for the current sample: units counted, the total, the concentration,
  the share. Each has a short label and, where needed, a gloss naming the comparison.
- If a tile needs two numbers, it is a table row, not a tile.
- On a phone the tiles wrap to two or three per row; labels shrink before values do.

## Sections

- **Story order.** The heading list alone should tell the argument: who earned, where it is
  concentrated, what each group earned, how markouts evolve, where the agreement breaks.
- **Heading:** a question or a claim. Under it, one line of muted type with the sample of
  this section (window, units, exclusions) when it differs from the header.
- **Inside a section:** takeaway sentence, controls, equation and symbol list, table, chart,
  definitions fold. Keep this order; do not interleave bullets, folds and tables.
- **Few sections.** Related tables share one section. A section with more than about five
  claims shows the top few and folds the rest.
- **End a part with a synthesis**: one or two sentences that connect its exhibits.
- **A distinct population gets its own subsection.** A side with no data becomes a one-line
  note, never an empty panel.
- **Method and sources last:** sample construction, classification rules, exclusions,
  caveats, each in its own closed fold. Sources are described in words; file paths stay out
  of reader-facing text (put them in an HTML comment if an agent needs them).

## Folds

- One fold style per page: `<details><summary>...</summary>...</details>`.
- Folds stack vertically, never two side by side.
- The summary names what is inside ("Wallet table definitions", "PnL components, fees and
  funding"), never "More" or "Show table".
- The visible page is the argument; folds hold the evidence: definitions, variants,
  robustness, nulls, coverage, provenance.

## Words

- Define each term where the reader first needs it, in words and, for a measure, as its
  formula. Use the field's standard term; do not coin vocabulary.
- Spell out an acronym at first use in each section.
- Percentages as "41%". Signed values with an explicit sign where the sign is information
  (+1.2 bps, -0.4 bps). Units on every number or in the column header.
- Check every adjective against the code: "median", "volume-weighted", "time-weighted",
  "per wallet". A wrong adjective is a wrong claim.
- Three or more numbers in one sentence become a list or a table.
- Leave out trivia ("3 of 1,000 rows dropped") unless it changes the reading.
- No build codes, step numbers or internal labels in headings or captions; name the rule in
  words.
- No agent voice and no history of the analysis ("we first tried", "after fixing"). The page
  states what is.
- A surprising number goes in a short remark with the test that would settle it, not under a
  label such as "unexpected".

## Hover definitions

A column header, group name or symbol the reader may forget can carry a hover (and tap)
definition: the name, the formula, one sentence. Keep hovers inside the viewport and
reachable by keyboard. Use them in addition to the definitions fold, not instead of it.
