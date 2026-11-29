# ai-productivity-templates

Editors and Claude Code skills for working with an AI agent on reports, slides and papers. The agent writes the draft; you edit the finished page in your browser, leave comments, and approve or reject each change it makes. Every round shows exactly what changed, word by word, with your edits in pink and the agent's in green.

## Gallery

### [Text editor](editors/text-editor/)

Click any paragraph of a rendered Markdown or HTML page and retype it. The next round shows every change by author, with comment threads and the agent's notes beside the text.

![Two rounds of edits on a Dickens passage: your edits in pink, Claude's in green, removed words struck through, a comment thread and Claude's notes on the right](docs/screenshots/text-editor.png)

### [Paper diff](editors/paper-diff/)

The base version and the proposed update side by side, compared word by word and cell by cell. Edit either side, comment, and accept or reject the agent's suggestions; tabs split text, tables and figures.

![The paper diff: base version on the left, proposed update on the right, changed words shaded, a comment and a suggestion from Claude with accept and reject buttons](docs/screenshots/paper-diff.png)

### [Slide editor](editors/slide-diff/)

Edit slides in place, leave comments, and approve or reject each change. Click **Slideshow** to present the animated deck directly from the editor.

![The slide editor showing a chart-rich slide and its Slideshow button](docs/screenshots/slide-diff.png)

### [make-editable](skills/make-editable/)

Ask your agent to "make this report editable" and any HTML report or deck becomes a page you can retype, highlight and comment on, with definitions that show on hover.

![The synthetic Fernlight revenue report with definition hovers and a comments panel showing a question and an AI reply](docs/screenshots/make-editable.png)

### [Hyperliquid market-maker PnL](examples/hyperliquid-market-maker-pnl.html)

Where volume and positive PnL are concentrated among 1,220 market-making wallets. Change the grouping or the sort and every row and bar follows.

![Where volume and positive PnL are concentrated: wallet groups by speed, sidedness and quote distance, each with the top wallet's, the next four's and the other winners' share of positive PnL](docs/screenshots/report-pnl-concentration.png)

Maker, taker and total markouts by inventory speed, from 10 seconds to 7 days. Pick the dates, the last horizon and the measure; hover a horizon to rank the groups.

![Maker and taker markout curves in basis points for five inventory-speed groups, from 10 seconds to 7 days after the fill](docs/screenshots/report-pnl-markouts.png)

### [Trading around HYPE price surges](examples/hyperliquid-surge-trading.html)

The original Hyperliquid event study traces price, market taker flow, and wallet flow around sharp upward and downward moves in HYPE.

![Event timeline: midpoint change, market taker flow and wallet maker and taker flow from 30 minutes before to 30 minutes after up and down surges](docs/screenshots/report-surge.png)

### [slides](skills/slides/) and [slide-review](skills/slide-review/)

A one-file HTML deck whose animated scenes explain a mechanism one step per click. The example follows one simulated trading day of a market maker in a fictional token: its quotes, its fills against the price, its position and hedges, markouts by horizon, and where its profit came from before and after fees. Charts draw in with a dot moving along the line, and bullets build one by one. slide-review checks a deck before anyone sees it: a fresh reader restates each slide, and a script measures every slide against 18 rules.

[Open the animated slide example on GitHub Pages](https://xinxin-m.github.io/ai-productivity-templates/skills/slides/examples/market-maker-day.html). Use Right Arrow or Space to advance.

![A slide from the example deck: the day's price path with the market maker's fills marked as triangles, and a two-minute close-up inset](docs/screenshots/slides.png)

### [literature-review](skills/literature-review/)

Turns a list of papers into a static site that opens from disk: an overview with a side menu, one card per paper (the main result with its number, the key equation with every symbol defined, the data, the limits and a DOI link) and method explainers. The example reviews nine published papers on market making and liquidity and adds a Kalman filter explainer.

![Overview of the market-making literature review, with the paper and methods index](docs/screenshots/literature-review.png)

### [Sequential games](examples/sequential-games.html)

The original quantitative interview guide has eight worked examples, six practice drills, and equations rendered by KaTeX. The [study-guide skill](skills/study-guide/) uses it as a starting point.

![Worked example 1 of the sequential games guide: the problem, the solution opened, and the value recursion in display math](docs/screenshots/study-guide.png)

## The loop

1. The agent drafts a report, a deck or a paper revision and serves it as a local web page.
2. You read the page as your reader will and fix it there: click any paragraph to retype it, select text and press H to highlight or C to comment.
3. Your edits and comments save as you type, into the document and a JSON file beside it. The agent reads them, replies to each comment (a reply that starts with `done` closes the thread) and revises.
4. The next round opens on what changed since the version you pick, colored by author: you in pink, the agent in green, deleted words in gray strikethrough.

## Repository layout

- [`editors/`](editors/) contains the text editor, paper diff, and slide editor.
- [`examples/`](examples/) contains complete reports and the sequential-games guide.
- [`skills/`](skills/) contains six reusable skills, their scripts, and template assets.
- [`docs/screenshots/`](docs/screenshots/) contains the gallery images.

## Quick start

```bash
git clone https://github.com/Xinxin-m/ai-productivity-templates.git
cd ai-productivity-templates
```

Three editors, each a local web page served by a Python script, and six skills. A skill is a folder with a `SKILL.md` file of instructions that Claude Code loads when your request matches it. Run these from the repository root:

| Piece | What it does | Try it |
|---|---|---|
| [Text editor](editors/text-editor/) | Edit the rendered page of a Markdown or HTML document; every change by author; comment threads | `python3 editors/collab/collab.py serve editors/text-editor/dickens.md` |
| [Paper diff](editors/paper-diff/) | Base and proposed versions side by side, with tabs for text, tables and figures | `python3 editors/paper-diff/serve_editable.py --root editors/paper-diff/demo --port 8713` |
| [Slide editor](editors/slide-diff/) | Edit slides, approve or reject the agent's edits one by one, staged new slides, present mode | `python3 editors/collab/collab.py serve editors/slide-diff/deck.html` |
| [make-editable](skills/make-editable/) | Makes any HTML report or deck editable, with comments and definition hovers | `python3 skills/make-editable/scripts/make_editable.py serve skills/make-editable/examples/fernlight.html` |
| [report](skills/report/) | One-file interactive HTML reports on public Hyperliquid data | `open examples/hyperliquid-market-maker-pnl.html` |
| [slides](skills/slides/) | One-file HTML deck with step-by-step animated scenes | `open skills/slides/examples/market-maker-day.html` |
| [slide-review](skills/slide-review/) | A fresh-reader pass, 18 style rules and a checker that measures every slide | `python3 skills/slide-review/scripts/check_deck.py skills/slides/examples/market-maker-day.html` |
| [literature-review](skills/literature-review/) | A literature review as a static site: overview with a side menu, one card per paper (result, key equation, data, limits), method explainers, LaTeX math | `open skills/literature-review/examples/index.html` |
| [study-guide](skills/study-guide/) | A one-file study guide with worked examples, exercises and KaTeX math | `open examples/sequential-games.html` |

`open` is macOS; use `xdg-open` on Linux. Open the original HYPE event study at `examples/hyperliquid-surge-trading.html`. Each server prints its URL; stop it with Ctrl+C. The Dickens page opens on clean text: press Show changes, or add `?show=changes&base=0` to the URL to see both rounds against the original. For the paper diff, open `http://127.0.0.1:8713/paper.html`.

Editing a demo changes its files. To preserve the original, run it from a separate checkout. The scripts in `editors/text-editor/make_demo.py` and `editors/slide-diff/make_demo.py` rebuild the demos in that checkout.

The agent drives the editors from the command line, for example `collab.py comments FILE` to list open threads and `collab.py reply FILE --id C3 --author Claude --text "done: ..."` to answer one; see [editors/collab/README.md](editors/collab/README.md) and [editors/paper-diff/README.md](editors/paper-diff/README.md). Any agent that can run a shell command works, such as Claude Code or Codex. Every author other than "You" shows in green, so `--author Codex` works the same as `--author Claude`.

## Use the skills in Claude Code

Claude Code loads personal skills from `~/.claude/skills/<name>/SKILL.md` ([docs](https://code.claude.com/docs/en/skills)). Copy or link all six folders there side by side, since some refer to each other by relative path:

```bash
mkdir -p ~/.claude/skills
cp -R skills/report skills/slides skills/slide-review skills/make-editable \
      skills/literature-review skills/study-guide ~/.claude/skills/
# or link them, so a git pull updates them:
for s in report slides slide-review make-editable literature-review study-guide; do
  ln -s "$PWD/skills/$s" ~/.claude/skills/$s
done
```

If `~/.claude/skills` already has a folder with one of these names, `cp -R` copies into it and mixes the two skills, and `ln -s` puts the link inside it; rename one of them first.

Claude uses a skill when your request matches its description, or when you type `/report`, `/slides` and so on. To use them in one project only, put them in that project's `.claude/skills/` folder instead. The editors need no installation.

## Requirements

- Python 3.9 or newer, standard library only, on macOS or Linux (the editor server uses `fcntl`, which Windows lacks).
- A current browser. Reports, slides, the literature review and the study guide open straight from disk.
- Playwright, only for `check_deck.py` and the test scripts: `pip install playwright && playwright install chromium`.
- The paper diff, the literature review and the study guide load the KaTeX math renderer from a public CDN, and the paper diff loads web fonts. Offline, formulas show as LaTeX source and fonts fall back to system fonts.

## Credits

- Dickens text: *A Christmas Carol* (1843), Stave One, from [Project Gutenberg](https://www.gutenberg.org/ebooks/46), public domain. The edits by "You" and "Claude" are invented.
- Both Hyperliquid reports use public trading data, including real assets, dates and on-chain wallet addresses. The literature review example summarizes nine published papers, each with its DOI link.
- The library, the company and the market in the two decks, and the farmers' markets use fictional demo data.
- `editors/collab/assets/note-editor.js` bundles TipTap, ProseMirror, linkifyjs and marked (MIT) and DOMPurify (Apache 2.0 or MPL 2.0). Their license texts and exact versions are in [THIRD_PARTY_NOTICES.txt](editors/collab/assets/THIRD_PARTY_NOTICES.txt); `note-editor-src/` rebuilds the bundle.
- Icons in the paper diff and the editor toolbar are from [Lucide](https://lucide.dev) (ISC; a few derived from Feather, MIT). Notices: [editors/paper-diff/THIRD_PARTY_NOTICES.txt](editors/paper-diff/THIRD_PARTY_NOTICES.txt) and the collab notices file above.
- The paper diff, the literature review and the study guide load [KaTeX](https://katex.org) (MIT) from cdnjs.

## License

MIT. See [LICENSE](LICENSE).
