# Slide demo: SaaS quarterly business review

A six-slide quarterly business review for a fictional software company (title, summary with headline numbers, a net new MRR chart against plan, an equation in MathML with a retention-by-plan chart, a pipeline table, next steps) on the shared engine in `../collab/`. The charts are inline SVG. All numbers are made up.

History: v0 Base (first draft), v1 You (one added phrase in a bullet), v2 Claude (rewrote the summary sentence, corrected one table cell, the coverage of the Mid-market segment, reworded the note under the table). Those three are the pending changes in the Changes tab, on slides 2 and 5. The Proposed tab holds one slide Claude staged with `propose` (insert at page 6).

```
python3 ../collab/collab.py serve deck.html
```

Try: Changes (3) then Approve or Reject on each change, or Approve all on this slide; Proposed then Approve to insert the staged slide; the thumbnail icon (top left) to reorder slides; the present icon (top right) for full-screen slides, Exit or Esc to return. `python3 make_demo.py` rebuilds the history from scratch (it deletes `.collab/`).

Slide format: each slide is one or more `<div class="draft-slide" data-slide="ID">` blocks separated by a blank line, with a shared `<style>` block first; see `../collab/assets/slides-template.html`.
