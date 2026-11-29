# collab: one editing page for documents an AI and a person write together

One Python file (`collab.py`, standard library only) serves one Markdown or HTML document as a page where you click the text and edit it, comment on it, and see what the AI changed since any earlier version. The one-column demo and the slide demo both run on this engine.

## The loop

1. The AI writes the draft; `python3 collab.py init FILE` records it as version 0, and `serve FILE` opens the page.
2. You edit the rendered text in place (autosave), select text and press C to comment or H to highlight.
3. The AI runs `python3 collab.py comments FILE` and reads every open thread.
4. It answers each thread with `reply --id C3 --author Claude --text "done: ..."` (or `working on it: ...`) and edits the file.
5. It records the edit with `commit FILE --author Claude --base N --note "what changed"`; `N` is the last version it read (see `log`), so your later saves are merged, not overwritten.
6. Next round the page shows exactly what changed: word diff against a version you choose, pink for You, green for any AI author, gray struck for removed text.
7. A `done` reply moves your thread to Closed; you can reopen it. Notes (`comment --kind note`) are side cards from the AI explaining a change.
8. For slides, `propose FILE --page 6 --html slide.html` stages a new slide in the Proposed tab; it enters the deck only when you press Approve.
9. History lives in `.collab/<file>/` next to the document (`versions.json`, `comments.json`, `edits.jsonl`); delete that folder to start over.
10. Repeat from step 2.

## Commands

```
python3 collab.py init    FILE [--version OLDFILE:Author:"note" ...] [--author Claude] [--note "..."] [--force]
python3 collab.py serve   FILE [--port N] [--no-open] [--timeout MINUTES] [--me You]
python3 collab.py log     FILE
python3 collab.py comments FILE [--all]
python3 collab.py comment FILE --author Claude --quote "exact text" --text "..." [--kind note]
python3 collab.py reply   FILE --id C3 --author Claude --text "done: ..."
python3 collab.py commit  FILE --author Claude --note "..." [--base N]
python3 collab.py propose FILE --page 6 [--mode insert|replace] --html SLIDE.html --author Claude --note "..."
```

`--timeout` is how long the server waits with no page requests before it exits (default 240 minutes). `--me` is the name shown in pink; every other author is green.

## What the page does

- Clean text (default) or Show changes; the choice is remembered. `?show=changes&base=0` in the URL opens a diff against version 0.
- Click any paragraph to edit it in place; each input autosaves, the header shows Saving, Saved and the last saved time.
- Select text and press C (comment) or H (highlight). Comment threads have reply, edit, delete and resolve. The Comments panel has Open, Closed and Notes tabs.
- The clock icon on a paragraph lists its earlier versions with Restore and Copy.
- Light and dark theme button, top right. The page polls every 3 seconds, so agent commits appear without a reload.
- Optional sidecar files in `.collab/<file>/`: `banner.txt` (one line shown at the top, for example the round number) and `highlights.json` (a list of quotes shown highlighted).
- Deck mode, for HTML with `data-slide` blocks (see `assets/slides-template.html`): slide thumbnails on the left (drag or use arrows to reorder, trash to delete), tabs Deck, Changes (n) and Proposed (n), Approve or Reject per change, Approve all on a slide, and a present button for full-screen slides with a bottom menu (arrows, page list, Exit).

## Files

- `collab.py`: server, history, merge logic and the agent commands.
- `assets/collab.html`: the whole page (HTML, CSS and JavaScript, no build step).
- `assets/note-editor.js`: the note editor used for comment notes, built from `assets/note-editor-src/` with esbuild (`npm install && npm run build` there). It bundles TipTap, ProseMirror, marked and DOMPurify; licenses are in `assets/THIRD_PARTY_NOTICES.txt`.
- `assets/slides-template.html`: the block format for slide decks.

Needs Python 3.9 or newer on macOS or Linux (it uses `fcntl`).
