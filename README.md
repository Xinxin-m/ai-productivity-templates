# ai-productivity-templates

Review what your AI agent wrote the way you review a colleague's work: edit the page itself, comment, and accept or reject each change. Point it at your own report, deck or paper with one command.

## Gallery

### [Review engine](editors/review-engine/)

One page for a document you and an agent write together. Click any paragraph and retype it, select text to comment or highlight, and see every round's changes by author: yours in pink, the agent's in green, removed words struck through. It opens Markdown, HTML reports, slide decks, LaTeX and Word files, and keeps a history of every version.

![Two rounds of edits on a short text: your edits in pink, Claude's in green, removed words struck through, a comment thread open](docs/screenshots/review-engine-text.png)

The same engine edits a slide deck: a slide strip on the left you can reorder, approve or reject each change, stage a new slide for approval, and present full screen.

![The deck in the review engine: slide strip on the left, each slide editable in place, tabs for Changes and Proposed slides](docs/screenshots/review-engine-deck.png)

### [Paper diff](editors/paper-diff/)

Two versions of a paper, report or statement side by side, compared word by word and cell by cell. Edit either side, comment, reject a change to keep the original, and let the agent answer with patches that appear in the page.

![The paper diff: base version on the left, proposed update on the right, the added sentence shaded green, a comment thread below](docs/screenshots/paper-diff.png)

### [slides](skills/slides/) and [slide-review](skills/slide-review/)

A one-file HTML deck whose animated scenes explain a mechanism one step per click. The example follows one simulated trading day of a market maker in a fictional token: its quotes, its fills against the price, its position and hedges, markouts by horizon, and where its profit came from before and after fees. Charts draw in with a dot moving along the line, and bullets build one by one. slide-review checks a deck before anyone sees it: a fresh reader restates each slide, and a script measures every slide against 18 rules.

[Open the animated slide example on GitHub Pages](https://xinxin-m.github.io/ai-productivity-templates/skills/slides/examples/market-maker-day.html). Use Right Arrow or Space to advance.

![Slides 2 to 4 of the example deck animating: the day's price path, fills marked on it, and a two-minute close-up](docs/screenshots/market-maker-day-slides-2-4.gif)

### [literature-review](skills/literature-review/)

Turns a list of papers into a static site that opens from disk: an overview with a side menu, one card per paper (the main result with its number, the key equation with every symbol defined, the data, the limits and a DOI link) and method explainers. The example reviews nine published papers on market making and liquidity and adds a Kalman filter explainer.

![Overview of the market-making literature review, with the paper and methods index](docs/screenshots/literature-review.png)

### [study-guide](skills/study-guide/)

A one-file guide with worked examples, practice drills and equations rendered by KaTeX. The [example](examples/sequential-games.html) is a quantitative interview guide on sequential games: eight worked examples and six drills.

![Worked example 1 of the sequential games guide: the problem, the solution opened, and the value recursion in display math](docs/screenshots/study-guide.png)

## Use it on your own file

```bash
git clone https://github.com/Xinxin-m/ai-productivity-templates.git
cd ai-productivity-templates
```

Python 3.9 or newer, standard library only, on macOS or Linux. Nothing to install; your file stays where it is.

| You have | Run | You get |
|---|---|---|
| A report as HTML | `python3 editors/review-engine/scripts/collab.py serve report.html` | every heading, paragraph, list, table and caption editable in place, with comments and history |
| A slide deck as HTML (`<section class="slide">`, reveal.js or your own) | `python3 editors/review-engine/scripts/collab.py serve deck.html` | a slide strip, reorder, per-slide history, approve or reject changes, present mode |
| Markdown, LaTeX or plain text | `python3 editors/review-engine/scripts/collab.py serve notes.md` | the same page; the file is saved byte for byte, only the words you edit change |
| A Word document | `python3 editors/review-engine/scripts/collab.py serve notes.docx` (needs [pandoc](https://pandoc.org/installing.html)) | the same page; `collab.py export notes.md` writes your edits back to .docx |
| Two versions of a paper, report or statement | `python3 editors/paper-diff/paper_diff_agent.py review old.md new.md` | base and proposal side by side, word by word, served at a local URL |

The page opens in your browser. History, comments and the original live in a `.collab/` folder next to your file; add it to your `.gitignore`. The paper diff keeps its state in `./paperdiff-review/`. Details and limits: [editors/review-engine](editors/review-engine/README.md) and [editors/paper-diff](editors/paper-diff/README.md).

Try the demos first. Each builds in a temporary folder and never edits the originals:

```bash
python3 editors/review-engine/demo/make_demo.py text   # a short text, three versions, four comments
python3 editors/review-engine/demo/make_demo.py deck   # the market-maker deck with edits, comments and a staged slide
python3 editors/paper-diff/demo/make_demo.py --out /tmp/paperdiff-demo --port 8851
```

## The loop

1. The agent drafts a report, a deck or a paper revision and serves it as a local web page.
2. You read the page as your reader will and fix it there: click any paragraph to retype it, select text and press H to highlight or C to comment.
3. Your edits and comments save as you type. The agent reads them from the command line (`collab.py comments FILE`), replies to each (a reply that starts with `done` closes the thread) and revises.
4. The next round opens on what changed since the version you pick, colored by author.

Any agent that can run a shell command works, such as Claude Code or Codex. Every author other than "You" shows in green, so `--author Codex` works the same as `--author Claude`.

## Use the skills in Claude Code

A skill is a folder with a `SKILL.md` file of instructions that Claude Code loads when your request matches it. Claude Code reads personal skills from `~/.claude/skills/<name>/SKILL.md` ([docs](https://code.claude.com/docs/en/skills)). Link the five folders there side by side, since some refer to each other by relative path:

```bash
mkdir -p ~/.claude/skills
for s in report slides slide-review literature-review study-guide; do
  ln -s "$PWD/skills/$s" ~/.claude/skills/$s
done
```

If `~/.claude/skills` already has a folder with one of these names, rename it first. Claude uses a skill when your request matches its description, or when you type `/report`, `/slides` and so on. The editors need no installation.

| Skill | What it does | Try it |
|---|---|---|
| [report](skills/report/) | A design spec for one-file interactive HTML reports: page order, controls, embedded data, light and dark | `skills/report/references/templates.md` |
| [slides](skills/slides/) | One-file HTML deck with step-by-step animated scenes | `open skills/slides/examples/market-maker-day.html` |
| [slide-review](skills/slide-review/) | A fresh-reader pass, 18 style rules and a checker that measures every slide | `python3 skills/slide-review/scripts/check_deck.py skills/slides/examples/market-maker-day.html` |
| [literature-review](skills/literature-review/) | A literature review as a static site | `open skills/literature-review/examples/index.html` |
| [study-guide](skills/study-guide/) | A one-file study guide with worked examples, exercises and KaTeX math | `open examples/sequential-games.html` |

`open` is macOS; use `xdg-open` on Linux.

## Repository layout

- [`editors/review-engine/`](editors/review-engine/): one engine for a text document, report or slide deck, with demos.
- [`editors/paper-diff/`](editors/paper-diff/): two versions side by side, with a demo.
- [`skills/`](skills/): five reusable skills, their scripts and template assets.
- [`examples/`](examples/): the sequential-games study guide.
- [`docs/screenshots/`](docs/screenshots/): the gallery images.

## Requirements

- Python 3.9 or newer, standard library only, on macOS or Linux (the servers use `fcntl`, which Windows lacks).
- A current browser. Slides, the literature review and the study guide open straight from disk.
- pandoc, only for Word files. Playwright, only for `check_deck.py`: `pip install playwright && playwright install chromium`.
- The paper diff, the literature review and the study guide load the KaTeX math renderer from a public CDN, and the paper diff loads web fonts. Offline, formulas show as LaTeX source and fonts fall back to system fonts.

## Credits

- The literature review example summarizes nine published papers, each with its DOI link. The market, the token and its prices in the slide example are simulated.
- `editors/review-engine/assets/note-editor.js` bundles TipTap, ProseMirror, linkifyjs and marked (MIT) and DOMPurify (Apache 2.0 or MPL 2.0). Their license texts and exact versions are in [THIRD_PARTY_NOTICES.txt](editors/review-engine/assets/THIRD_PARTY_NOTICES.txt); `note-editor-src/` rebuilds the bundle.
- Icons in the paper diff and the editor toolbar are from [Lucide](https://lucide.dev) (ISC; a few derived from Feather, MIT). Notices: [editors/paper-diff/THIRD_PARTY_NOTICES.txt](editors/paper-diff/THIRD_PARTY_NOTICES.txt).
- The paper diff, the literature review and the study guide load [KaTeX](https://katex.org) (MIT) from cdnjs.

## License

MIT. See [LICENSE](LICENSE).
