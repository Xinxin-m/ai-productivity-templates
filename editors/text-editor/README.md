# One-column demo: Dickens, three rounds

A short passage edited over three versions on the shared engine in `../collab/`.

- v0 Base: the original opening of Stave One.
- v1 You: edits for a modern reader (pink), two bracketed notes, three margin comments, two highlights.
- v2 Claude: its changes (green, removed text gray struck), two side notes (N1, N2), and replies to the comments. Two replies start with `done` (those threads are in Closed), one with `working on it`.

```
python3 ../collab/collab.py serve dickens.md
```

Open `http://127.0.0.1:PORT/?show=changes&base=0` (the port is printed) to see both rounds against the original. Without the query string the page opens on Clean text; press Show changes. `python3 make_demo.py` rebuilds the history from scratch (it deletes `.collab/`).

Try: click a paragraph and type; select words and press C or H; open Comments, then Closed and Notes; use "Changes since" to compare with v1; press the clock icon on a paragraph to restore an earlier wording.

## Source of the text

Charles Dickens, *A Christmas Carol in Prose; Being a Ghost Story of Christmas* (1843), Stave One, paragraphs 1 to 6. Public domain. Text from Project Gutenberg, ebook 46, https://www.gutenberg.org/ebooks/46 ; the Project Gutenberg header and license were removed. The "You" and "Claude" edits are invented for the demo.
