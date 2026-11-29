# Slide rules S1 to S18

Format: `[ID] **Name.** Rule. Why. *Check:* how it is checked.` `mechanical` rules are measured by
`scripts/check_deck.py`; `reader` rules need a person or a fresh agent. The checker reads this file for the
names, so keep the format.

## Words, story, order

- [S1] **Plain language.** Short sentences, one claim each, no filler or stock phrases, no jargon without a definition, no emojis or dashes used as punctuation tricks. Why: the audience hears each slide once. *Check:* reader.
- [S2] **The title states the finding.** A sentence the slide proves, or a short question the slide answers; at most 15 words; the important words first. Why: the titles read alone should tell the argument. *Check:* mechanical (word count); reader (finding or label).
- [S3] **One question per slide.** The slide answers the question its title asks, and nothing else. Why: two questions make the slide unreadable and the title false. *Check:* reader.
- [S4] **Order tells the story.** Read the titles alone: they form the argument, and each slide needs only the slides before it. Answer and limits are visible, not buried. Why: nobody can flip back during a talk. *Check:* reader.
- [S5] **Terms and symbols are defined on first use.** Every term, abbreviation, symbol and group name is defined on its slide or an earlier one, by a hover or one line. Why: the audience does not remember letters. *Check:* reader.

## Layout

- [S6] **Nothing overflows or collides.** No element leaves its slide or box, no text is clipped, and no two labels touch. Why: clipped or overlapping text looks broken and hides content. *Check:* mechanical.
- [S7] **Font sizes.** Nothing below 16 px on the 1280 x 720 stage; body text 18 px or more; SVG text counted at its drawn size. Why: the deck is read from the back of a room and on a phone. *Check:* mechanical.
- [S8] **Contrast.** Text against its background at least 4.5:1 (3:1 for text of 24 px or more), in light and in dark. Why: a color that works on white vanishes on black. *Check:* mechanical.
- [S9] **One exhibit per slide.** One figure, table, equation or animated scene, as large as the body allows. More than one means split the slide. Why: the eye needs one place to land. *Check:* mechanical.
- [S10] **Charts label themselves.** Both axes titled, ticks readable, series named next to the line or in a legend inside the plot, no separate caption needed. Why: a chart that must be explained by a bullet is unfinished. *Check:* mechanical (axis titles, direct labels); reader (meaning).
- [S11] **Units everywhere.** Every axis title, table header and number with a unit states it (minutes, per hour, %), and one quantity keeps one unit across the deck. Why: a bare number cannot be judged. *Check:* mechanical (unit in axis titles and table headers); reader (consistency).
- [S12] **Equation variables are defined.** Every variable in an equation is defined right under it with its unit; the equation is one line and large. Why: an undefined symbol stops the talk. *Check:* mechanical.
- [S13] **Few, short bullets.** At most 5 bullets of one sentence each, and none restating what the exhibit shows. Why: bullets that echo the figure compete with it. *Check:* mechanical (count, length); reader (echo).
- [S14] **Color keeps its meaning.** One accent for chrome; every data color means one thing on every slide, in both themes. Why: color that changes meaning misleads. *Check:* reader.

## Motion and delivery

- [S15] **Animation shows change, one idea at a time, and ends readable.** Each step adds or moves one idea; the scene holds between steps; the end state and the reduced-motion version show the full picture. Why: motion that does not carry the concept distracts. *Check:* mechanical (end state under reduced motion); reader (one idea per step).
- [S16] **Nothing renders that the speaker will not say.** Sources, paths, filters and working remarks go to the speaker notes. Why: small print competes with the message. *Check:* reader.
- [S17] **The slide uses its height.** A figure or table fills what the title leaves; a short text body is centered; no crowded top over an empty bottom. Why: unplanned empty space reads as unfinished. *Check:* mechanical (empty band below content), reader.
- [S18] **The deck fits a phone.** At 390 px wide the whole stage is visible and scaled, nothing is cut off, and the controls do not cover it. Why: decks are opened from a message. *Check:* mechanical.
