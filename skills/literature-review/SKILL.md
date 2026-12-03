---
name: literature-review
description: >-
  Build a literature review as a static website: overview with a side menu, topic pages with one card per paper (result, key equation, data, limits), method explainers, LaTeX math.
---

# Literature review

A literature review site is a folder of plain HTML pages that opens from disk (`file://`) with no
server and no build step. An overview page lists the topics and methods; each topic page holds one
card per published paper; each method page explains one estimator or model that the papers use. A
side menu, a search box (press `/`), a paper filter and a light and dark switch work on every page.
Formulas are written in LaTeX and rendered by KaTeX in its Computer Modern fonts.

| Folder | What it holds |
|---|---|
| `template/` | The starter site: `index.html` (overview), `topic.html` (paper cards), `method.html` (explainer), `site-data.js` (menu and search), `assets/site.css`, `assets/site.js`. Every slot holds text that says what goes there. |
| `examples/` | A finished mini site on market making and liquidity: nine published papers in two topic pages and a Kalman filter explainer. It uses `../template/assets/`. |

Open `examples/index.html` in a browser before reading any source.

## Page types

| Page | Holds | Example |
|---|---|---|
| Overview (`index.html`) | Eyebrow, title, a lead that says what the review covers, jump links, then one directory section per menu group with a card per page (title, one-sentence summary, paper count). | `examples/index.html` |
| Topic page | Title, a lead that states what the papers together find, the filter bar, then one paper card per paper. | `examples/speed-and-market-making.html` |
| Method page | One method explained from problem to model to derivation, a worked example with invented numbers, then how one named paper uses it, with page citations. | `examples/kalman-filter.html` |

Topic pages answer "what does the literature find"; method pages answer "how does this estimator
work". A paper card links to the method page where its estimation uses that method (in the examples,
"Kalman filter" in two cards links to `kalman-filter.html`).

## The paper card

Copy the first `<article class="paper">` in `template/topic.html`. The card shows four things closed
and the rest behind "Read Paper Details":

| Slot | Content |
|---|---|
| `id` | Author-year slug, for example `hendershott-menkveld-2014`. The details region is `details-<id>`. |
| Title (`h2`) | The paper's title in title case. |
| `paper-meta` | Authors · year · journal (or "working paper, month year"). |
| `finding` | The main result in one sentence with its headline number and unit. |
| Key equation | The one equation the finding comes from, display math. |
| Main Question | The paper's question in its own terms. |
| Data | Market, source, period, number of units, how actors are identified. A theory paper: "None; a model of ...". |
| Unit Of Observation | What one row is (stock × day) and N. |
| Equations And Variables | One `equation-item` per equation inside `<div class="equations">`: the equation, a `dl.variables` list defining every symbol, Estimation, Result bullets, and a `source-ref` line. |
| Limits | What the design cannot show in the paper's own setting. |
| Primary Source | A DOI link to the publisher record. |
| Reading Status (optional fold) | Which version was read and what was checked against it. |

Card content rules:

- **Describe the published paper only.** Its question, data, equations and results. Keep your own
  project, hypotheses and to-do notes out of the card; they belong in a separate page or file.
- **Every number cites its place**: table, equation or page, for example "(Table 5, p. 28)". Say
  which version the pages refer to when it is not the published one.
- **Use the paper's notation.** If you rename a symbol, say so in the variable list.
- **Limits are the paper's limits**: sample coverage, what is assumed and not tested, association
  versus cause. Not what the paper fails to tell you about your own question.
- A paper whose equations you could not check gets a card without the equation block, and the
  Reading Status fold says so. Never fill an equation from memory.

## Build a site for a new topic

1. **Copy the template**: `cp -R template my-review`. Rename `topic.html` and `method.html` to
   slugs that name their content (`price-pressure.html`), or keep them as the first pages.
2. **Group the papers.** From the list of papers, write two to six topics, each one a question the
   papers answer. A paper may sit in two topics; give it the same card and the same `id` in both.
3. **Read each paper and fill one card**, in the order of the table above. Write the finding last,
   once the results are in front of you.
4. **Write each topic's lead after its cards**: one or two sentences that state what the papers
   find together. A reader who stops at the lead should know the answer.
5. **Write method pages** for the estimators that two or more cards rely on, or that a reader must
   understand to trust a result. Follow `template/method.html` section by section.
6. **Register every page and paper** in `site-data.js` and add each page's card to `index.html`
   (next section).
7. **Verify** (last section).

## Add a page to the side menu

The side menu and the search index are built at load time from `site-data.js`, so a page is
registered in one place:

```js
{group: 'Literature', pages: [
  {title: 'Price Pressure', href: 'price-pressure.html', summary: 'How dealer inventory moves prices.'},
]},
```

- `group` is the menu heading; pages appear in the order listed. A new group is a new object in `nav`.
- The current page is marked automatically.
- Add the same page as a `directory-entry` card on `index.html`, with the same summary and the paper count.
- Add one entry per paper to `papers` so search finds it:
  `{title: '...', authors: 'Hendershott & Menkveld', year: 2014, href: 'price-pressure.html#hendershott-menkveld-2014'}`.
  A search hit opens that card.
- Start the new HTML file from a template page so it has the same head, top bar, empty
  `<aside id="sidebar">` and search dialog. Set its `<title>` and eyebrow.

## Equations

Write TeX between `\( ... \)` for inline math and `\[ ... \]` for display math. KaTeX renders both
after the page loads. Dollar signs are not math delimiters, so "$10,000" in prose is safe.

- **Every symbol is defined** next to the equation that introduces it: in the card's `dl.variables`
  list, or on a method page in the sentence before the equation and a Symbol | Meaning table after
  it. Give the unit and what a positive value means.
- **Display math goes in a scroll box** so a long equation scrolls instead of widening the page:
  `<div class="math-scroll">\[ ... \]</div>`. A "Scroll sideways" hint appears when it overflows.
  Never put the box inside a `<p>`.
- **Multi-letter names are upright**: `\text{Spread}_i`, `\operatorname{Cov}(x, y)`,
  `\mathbf{1}^{\text{EPM}}`. Plain `HFT` sets three italic variables multiplied together; use it
  only when the paper does.
- **Systems of equations** use `\begin{aligned} p_t &= m_t + s_t \\ m_t &= m_{t-1} + w_t \end{aligned}`,
  with `&=` so the equals signs line up and keep their spacing.
- Transpose is `x'`, an estimate is `\hat{\beta}`, a surprise is `\tilde{n}`; `\widehat` and
  `\widetilde` only over several letters.
- **Escape HTML characters inside math**: write `&lt;` for `<`, `&gt;` for `>` and `&amp;` for the
  alignment `&` when you edit HTML by hand. KaTeX reads the decoded text.
- Inline math is set at 1.1 times the surrounding text size (KaTeX's own default is 1.21), which
  reads as the same size as the sans-serif body text. Change `.katex{font-size:...}` in `site.css`
  if you change the body font.
- Offline, the CDN does not load and formulas show as their TeX source, which stays readable.

Pages that hold MathML instead of TeX can be converted: pandoc's HTML reader turns `<math>`
elements into TeX (`pandoc -f html -t json` gives one `Math` node per formula).

## Citations

- In a card, the publisher record goes in Primary Source as a DOI link: `https://doi.org/...`.
- In running text on a method page, cite as "Author and Author (year)" and link the name to the
  DOI. Point page and section references at the version you read, in the link text: "(published
  article, Section 2.1, pp. 2278-2279)".
- Results cite table and page, equations cite equation number and page, in the `source-ref` line
  of each equation item.
- Invented numbers for teaching are labelled "invented" in bold before they appear and never sit
  in the same paragraph as a paper's estimates.

## Look

- Colors are tokens in `site.css`: `--bg`, `--fg`, `--muted`, `--line`, `--soft`, `--strong`. Light
  is `:root`; dark is `html[data-theme=dark]`. A script in each page's head applies the stored
  choice or the system setting before the page paints, so there is no flash.
- Body text is the system sans-serif at 16 px; headings are set by size and weight; rules separate
  blocks, with no filled boxes.
- At 850 px and below the side menu becomes a drawer opened by Menu and closed by Escape or a link.
  At 600 px and below detail rows stack. The page never scrolls sideways; tables and equations
  scroll inside their own boxes.

## Verify

Open every page in a headless browser (one with no window) at 1440 px and 390 px, light and dark,
and check:

1. No console errors, and `document.querySelectorAll('.katex-error').length` is 0 on every page,
   with all details opened (`document.querySelectorAll('[hidden]').forEach(e => e.hidden = false)`).
2. No TeX delimiter left in the visible text (`\(`, `\[`), so every formula rendered.
3. `document.documentElement.scrollWidth <= clientWidth` at 390 px: no sideways page scroll.
4. Every relative link and every `site-data.js` href opens an existing file and `#id`.
5. The side menu lists every page and marks the current one; on a phone, Menu opens it and a
   link closes it.
6. Read Paper Details, Expand All, Collapse All and the filter work; `/` opens search and a paper
   hit opens its card.
7. Look at the screenshots: equations centred, symbols in the variable lists aligned with their
   definitions, no clipped formula.

## Neighbours

- For a one-file report of your own results rather than a review of others', see `../report/SKILL.md`.
- To let a reader edit a page and leave comments, point the review engine at it, see `../../editors/review-engine/README.md`.
