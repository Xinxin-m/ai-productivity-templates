# Review engine: edit what an AI agent wrote, in the page itself

One Python file (`scripts/collab.py`, standard library only) turns a report, a slide deck, a Word file or a Markdown or LaTeX text into a page you edit by clicking. Select words to comment or highlight. Every round shows what changed, by author: yours in pink, the agent's in green, removed words struck through. The agent reads your comments from the command line, replies, and edits the file; you accept or reject each of its changes.

![Text mode: two rounds of edits, a comment thread open](../../docs/screenshots/review-engine-text.png)
![Deck mode: slide strip on the left, tabs for Changes and Proposed slides](../../docs/screenshots/review-engine-deck.png)

Run the commands from this folder (`editors/review-engine/`).

## Use it on your own file

You need Python 3.9 or newer. For Word files you also need [pandoc](https://pandoc.org/installing.html) (`brew install pandoc` on macOS, `apt install pandoc` on Debian or Ubuntu). Nothing else is installed, and your file stays where it is.

```bash
# 1. An ordinary HTML report: every heading, paragraph, list item, table and figure caption is editable in place
python3 scripts/collab.py serve report.html

# 2. An HTML slide deck (<section class="slide">, reveal.js, or your own): slide strip, drag to reorder, per-slide history
python3 scripts/collab.py serve deck.html

# 3. A Word file: pandoc turns it into Markdown beside it; `export` writes your edits back to .docx
python3 scripts/collab.py serve notes.docx
python3 scripts/collab.py export notes.md
```

The page opens in your browser. Click any text to edit it, select words to comment, and use the history icon to see who changed what. Markdown (`.md`), LaTeX (`.tex`) and plain text (`.txt`) files open the same way and are saved byte for byte: only the words you edit change.

What happens to your file:

- A report or deck is split into blocks once, on the first `serve`, by adding blank lines between blocks (and `data-slide` on slides). The original is kept in `.collab/<file>/original.html`. Your page's CSS is kept and scoped to the editor, and your scripts are kept but never run while you edit.
- `python3 scripts/collab.py convert deck.html --out deck.editable.html` converts any deck or report to the editable block form without opening anything.
- `python3 scripts/collab.py export deck.html --html deck.final.html` writes a playable page back out: your original head and scripts plus the slides as they stand now (add `--force` to replace an existing file).
- History, comments and the original live in a `.collab/` folder next to the file. Add `.collab/` to your `.gitignore`.
- Your name on edits is `You`; use `--me "Ada"` to change it.
- Word: headings, paragraphs, lists, tables, emphasis, links, footnotes and images survive; the output reuses the styles of your original `.docx`. Comments and tracked changes in the Word file, text boxes and page layout do not.

`python3 scripts/collab.py --help` lists every command; `python3 scripts/collab.py serve --help` explains the options of one.

## Try the demos

```bash
python3 demo/make_demo.py text    # a short text, three versions, four comments
python3 demo/make_demo.py deck    # the market-maker deck from skills/slides, with edits, comments and a staged slide
```

Each prints the `serve` command to run. The demo is built in your system temp folder, so the originals never change; run the script again to reset it. For the text demo, add `?show=changes&base=0` to the URL to see both rounds against the first version.

## The loop

1. You or the agent start with a file; `python3 scripts/collab.py serve FILE` opens the page. The first version is recorded automatically.
2. You edit the rendered text in place (it autosaves), and select text and press **C** to comment or **H** to highlight.
3. The agent lists your open threads with `comments FILE`, answers each with `reply --id C3 --author Claude --text "..."` (add `--addressed` for a green check; a reply that starts with `done` closes the thread), edits the file with its normal tools, and records the edit with `commit FILE --author Claude --base N`. `N` is the last version it read (`log FILE`), so your later saves are merged, not overwritten.
4. Or the agent works in a pass: `pass-start`, edit the work copy, `pass-diff` to see what you changed meanwhile, `pass-apply` (blocks you changed or have open keep your text), `pass-finish` to cut the next version.
5. The next round shows the changes since the version you pick. A staged slide (`propose FILE --page 6 --html slide.html`) enters the deck only when you press Approve.

Any agent that can run a shell command works, such as Claude Code or Codex. Every author other than you shows in green.

## Commands

`python3 scripts/collab.py --help` lists them all, and `serve --help` explains the options: `serve`, `convert`, `export`, `init`, `commit`, `comment`, `reply`, `comments`, `log`, `pass-start`, `pass-diff`, `pass-apply`, `pass-refreeze`, `pass-finish`, `propose`.

## What the page does

- Clean text by default, or Show changes; the choice is remembered. Click any block to edit it; the header shows Saving and Saved.
- Comments panel with Open, Closed and Notes tabs; threads have reply, edit, delete and resolve. Notes are side cards from the agent explaining a change.
- The clock icon on a block lists its earlier versions with Restore and Copy. Undo and redo cover your edits. Light and dark theme button; the page polls every 3 seconds, so agent commits appear without a reload.
- Deck mode (any deck with slide blocks): slide strip with drag-to-reorder and delete, tabs Deck, Changes and Proposed, Approve or Reject per change, a present button for full-screen slides.

## Files

- `scripts/collab.py`: the server, history, merge logic and the agent commands.
- `assets/collab.html`: the whole page (HTML, CSS and JavaScript, no build step). `assets/slides.html` is the block format for decks.
- `assets/note-editor.js`: the note editor for comments, built from `assets/note-editor-src/` with esbuild (`npm install && npm run build` there). It bundles TipTap, ProseMirror, marked and DOMPurify; licenses are in `assets/THIRD_PARTY_NOTICES.txt`.
- `demo/make_demo.py`: builds the two demos.

Needs Python 3.9 or newer on macOS or Linux (it uses `fcntl`).

## Limits

- The server binds to 127.0.0.1 and has no login: it is for one person on one machine.
- Markdown tables show as text, not as a table grid.
- Word comments, tracked changes and text boxes are not carried over; `export` writes the Markdown back to .docx with the styles of your original.
- To compare two versions of a long text side by side, use [paper diff](../paper-diff/).
