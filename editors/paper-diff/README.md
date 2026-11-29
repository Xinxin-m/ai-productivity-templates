# paper-diff: a two-column diff page for revising a paper

The page puts the base version on the left and the proposed update on the right, word by word. You click any paragraph on either side and type in the rendered text (no LaTeX or HTML source); highlights stay while you edit and your typing shows in pink, the proposal in green. Each change has a reject (x) button, each block a done tick and comments. Everything autosaves to `PAGE.edits.json` beside the page. Python 3 standard library only; KaTeX and fonts load from a CDN.

**Build** (Markdown, text or LaTeX files, or a folder of `.tex` files):
`python3 build_paper_diff.py --old base.md --new proposed.md --out paper.html [--title T] [--old-label "Base version"] [--new-label "Proposed update"]`, then `python3 serve_editable.py --root <folder of paper.html> --port 8713` and open `http://127.0.0.1:8713/paper.html`. A table or figure is a title line (`Table 1: ...`), the table rows or `![alt](file.svg)`, and note lines, with no blank line between. Rebuilding with a new proposal keeps your edits, ticks and comments. PDF figures are converted with `pdftoppm` (poppler-utils), which Linux needs installed; on macOS `sips` is the fallback, and without either the page shows "Image not found" in place of a PDF figure.

**Agent loop:** `python3 paper_diff_agent.py status paper.html` lists your edits, additions and comments; `patch paper.html --unit ID --text "..." [--mode apply|suggest|note]` answers (apply replaces your text only if it is unchanged, otherwise it appears as a suggestion card); `export paper.html --out final.md` writes the approved text in the source format.

**Tabs:** the default tabs are Text, Tables, Figures, each showing its count. Block types are prose, heading, equation, list, quote, code, footnote, table, figure. Pass `--tabs tabs.json` with `[{"label": "Equations", "kinds": ["equation"]}, {"label": "Appendix", "section": "^Appendix"}, ...]` or repeat `--tab "Label=kind,kind@section_regex"`. A change goes to the first matching tab; a tab with no `kinds` takes any type; unmatched changes go to the first tab. See `demo/tabs.custom.json`.

**Demo:** `demo/` holds a fictional paper (two versions, two comments and one agent suggestion already in place). Check it with `python3 tests/test_page.py` (needs `playwright`). To rebuild the demo page after editing `demo/base/paper.md` or `demo/proposed/paper.md`:
`python3 build_paper_diff.py --old demo/base/paper.md --new demo/proposed/paper.md --out demo/paper.html --title "Rain and Retail: Weather Shocks and Farmers' Market Sales"`.
