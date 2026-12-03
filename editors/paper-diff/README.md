# paperdiff: review two versions of a text in one editable page

paperdiff turns two versions of a paper, report or statement (`.md`, `.txt`, `.tex`, or `.docx` through pandoc) into one web page: old text on the left, new text on the right, word by word. You edit the rendered text in place, reject single changes, tick blocks as reviewed and write comments; everything autosaves to disk beside the page, and a coding agent can read your edits, answer your comments inside your threads and export the approved text back to Markdown or LaTeX.

## Try it

```
python3 paper_diff_agent.py review OLD.md NEW.md
```

It builds `./paperdiff-review/review.html`, starts a local server on the first free port from 48600 and prints the URL. Options: `--port N`, `--out DIR` (where the page and your review state live), `--user NAME` (your name on comments, default `You`). `OLD` and `NEW` can also be folders of `.tex` files (`main.tex` and what it `\input`s, else every `.tex` in name order). For `.docx` the command runs `pandoc FILE -t gfm` first; without pandoc it stops with a message telling you to install it or convert the file yourself. Running the command again on the same `--out` serves the existing page and your state; use a new `--out` for a fresh page.

Requires Python 3. The page loads KaTeX from a CDN for formulas. Try the sample content: from this folder run `python3 demo/make_demo.py --out /tmp/paperdiff-demo --serve`, which serves on a free port (or `--port N`) and prints the URL to open (running it again resets the demo; never point `--out` at a folder you care about).

## What you see and do

- Text, Tables and Figures each get their own tab; a tab appears only when that kind of block changed, so a text without tables or figures has no empty tabs. Headings make the section menu.
- Click a paragraph on either side and type. Your insertions are pink, your deletions of proposed text pink and struck, the proposal's own insertions green. Formulas and references are locked; your text is stored as source (LaTeX or Markdown). Table cells in the proposed table are editable too.
- Each block has three icons: reject (keep the base text), comment, and restore (take the latest proposal back). A tick marks a block reviewed and stays where it is; the Done group collects blocks finished in an agent pass (toggle Ticked or No edit, sort Latest first or Document order).
- Comments are a checklist: open, answered by the agent (green check, still open), or closed by you. You reply with the reply icon, flag a comment as high priority (its own tab) and resolve it; closed comments sit in a list with Reopen.
- Undo and redo (header buttons, Cmd-Z, Cmd-Y, Cmd-Shift-Z) cover ticks, rejections, restores, deletions, comments and replies. The page works in several browser tabs at once and never overwrites a newer save with an older one.

## The review loop

1. You edit, comment and tick in the page. Nothing else is needed; the server (`serve_editable.py`) saves to `PAGE.edits.json`.
2. You tell the agent to look. The agent never writes `PAGE.edits.json`; it answers through patches in `PAGE.agent.json`, which the open page shows within about 3 seconds without a reload and without touching the text you are typing.
3. The agent runs a pass (below), then you read its answers, resolve comments and continue.
4. When you are happy, `export` writes the approved text.

### Agent pass (freeze and merge)

All commands except `review` take `PAGE.html` (`python3 paper_diff_agent.py COMMAND PAGE.html ...`).

1. `pass-start` freezes the page state (edits, cells, comments) in `PAGE.pass.json`. While a pass is open, `propose`, `done`, `addressed`, `add-comment`, `reply` and `flag` are staged in that file, not written to `PAGE.agent.json`. You keep editing; nothing you type is overwritten.
2. `pass-diff [--json]` lists what you changed since the freeze, per unit: your text diff, additions (inline notes you typed), deletions, per-cell changes, new comments and replies, ticks, rejects, restores, plus the units you have open now. Values the agent wrote are never listed as yours. `since-pass` is the same comparison against the last version when no pass is open. Move each inline note into a comment with `add-comment --unit U --text "..."` and then `propose` the text without it.
3. Work on the text: `propose --unit U --text NEW [--comment CID] [--note "one line"]` (unit ids are printed by `status` and `pass-diff`; table blocks are written `h:ID`) puts NEW on the right-hand side; with `--comment` the note goes into a reply inside that comment's thread, otherwise it becomes one short note card. For a table block use `--unit h:ID --cells '{"row,col": "text"}'` (cells numbered from 0: row 0 is the header row, so the first data row is 1); only the named cells change. `addressed --comment CID [--text "..."]` ticks a comment green. `done --unit U ...` moves ticked, rejected or untouched blocks to Done; it refuses a block that is not ticked or rejected and has an edit or an open comment, unless `--force`. Each done block carries the time of the agent's `done`.
4. `pass-apply` lands the staged changes unit by unit and prints a JSON report. A unit or cell you changed since the freeze keeps your content (`kept_hers`); a unit you have open now (the page reports your focus every 2 seconds, expiring after 15) waits and lands on a later `pass-apply`; the rest lands. Running it twice changes nothing.
5. `pass-refreeze` (once per pass) freezes again so the agent can address what was kept as yours; the rest waits for the next pass. `pass-finish [--note ".."]` refuses while a change is deferred, then cuts the next version and removes the pass file. `PAGE.passes.json` lists the versions: V0 (the original, recorded at the first `pass-start`), V1, V2, and so on. `mark-pass` is `pass-finish` when a pass is open and otherwise records a plain baseline; `backfill-pass` builds a baseline for a page that has history but no passes file.

When a proposal meets text you changed: a proposal written after your edit may replace your text for a paragraph, with your text kept in `priorText`, quoted as a short excerpt in the reply (a "show more" icon opens the full text) and recoverable with Cmd-Z or the restore arrow; a proposal written before your edit leaves your text and waits behind the restore arrow. For a table cell you changed, your text always stays and the proposal waits behind the restore arrow with a note saying so.

Other agent commands: `status [--json]` (everything you edited, kept, deleted, rejected, ticked or commented on, including table cells with the text before and after), `patch --unit U --text NEW [--mode apply|suggest|note] [--expect TEXT]` (older patch format: applies only if the unit still holds `--expect`, otherwise a suggestion card with Apply and Dismiss), `reply --comment CID --text "..." [--resolve]`. Patches are `{"id": P, "created": ISO-UTC, "ops": [...]}` in `PAGE.agent.json`, applied once by id and never over your later action; ops are `propose`, `done`, `addressed`, `add`, `set`, `reply`, `resolve`, `reopen`, `retire`, `keep`, `strip`.

### Export

`python3 paper_diff_agent.py export PAGE.html --out FILE` (a folder when the page was built from a folder) writes the proposed document in its source format with your text edits, kept originals, deletions and rejected changes applied, and patches the page has not loaded yet. It never overwrites the source by itself: `--out` must not be one of the source files (the command refuses); point it elsewhere and compare. Table cell edits are not written into the Markdown or LaTeX tables (column alignment and macros make that unsafe): `export` writes `FILE.table-cell-edits.md` beside the output, one line per cell with the table, the cell, the text before and the text after, to apply by hand.

## Files beside the page

| File | Written by | Holds |
|---|---|---|
| `PAGE.html` | builder | the page, with the source blocks needed for export embedded |
| `PAGE.edits.json` | server | your edits, comments, ticks, rejected changes, applied patches, revision |
| `PAGE.edits.prev.json`, `PAGE.edits.history.jsonl` | server | the version before the last save; every accepted change set (append-only) |
| `PAGE.agent.json` | agent | patches |
| `PAGE.pass.json`, `PAGE.passes.json`, `PAGE.presence.json` | agent, page | the open pass; the version list and baselines; the units you have open |

The browser keeps unsaved changes in localStorage and replays them on the disk state, never over it. Keep these files out of version control if the text is private.

## Limits

- Input is Markdown, plain text and LaTeX; `.docx` is converted one way through pandoc and nothing is written back to the `.docx`. PDF input is not supported.
- Figures are shown (images inlined, PDFs rasterized with `pdftoppm` when installed) but not edited; table cells are edited as plain text.
- The server binds to 127.0.0.1, rejects requests whose Host or Origin is not local (127.0.0.1 or localhost on its own port) and has no login: it is for one person on one machine.
- Formulas need the KaTeX CDN, so they render only online.
- Table cell edits are exported as a change list, not written into the source.

## Files in this kit

`build_paper_diff.py` (builds the page), `serve_editable.py` (static server that saves `*.edits.json`), `paper_diff_agent.py` (`review` and the agent commands), `page.js` and `page.css` (the front end, inlined by the builder), `demo/make_demo.py` (sample content).
