---
name: study-guide
description: >-
  Build a standalone HTML study guide with a contents rail, worked examples,
  exercises with collapsible answers, and KaTeX for mathematical notation.
---

# Study guide

Use the original `examples/sequential-games.html` from the repository, or download the [hosted sequential games example](https://xinxin-m.github.io/ai-productivity-templates/examples/sequential-games.html), as the starting file. It is a complete guide with inline styles and scripts. Open it directly in a
browser. KaTeX and its math fonts load from cdnjs.

## Make a guide on another topic

1. Copy the example to the requested destination. Set the document title, the
   heading and the introduction to the new topic.
2. Write the method in `.unit` sections. Give each section a stable ID and its
   heading a matching contents link. Keep existing IDs when restyling a guide.
3. Use `.example` for worked problems and `.drill` for exercises. Place the setup,
   information available to the reader and the question above the answer. Put
   solutions and optional derivations in native `<details>` with descriptive
   `<summary>` labels. Use `.depth` for an optional extension.
4. Wrap wide tables in `.tablewrap` with a focusable, labelled region. Use
   `.term` with `data-definition` and `tabindex="0"` for definitions accessible
   by pointer and keyboard.
5. Update the contents rail in reading order. Use `.toc-unit` for a group that
   opens to show subsection links. Retain the mobile contents drawer and the
   system theme with its light and dark override. Keep the guide portable by
   using embedded CSS and JavaScript and removing private or local links from
   copies intended for sharing.

## Set math

The example pins the KaTeX 0.16.9 stylesheet, core script and auto-render
extension. Keep the stylesheet so KaTeX can load its own math fonts. Let both
deferred scripts load before calling `renderMathInElement` on the main content.

- Use `\(...\)` for inline math and `\[...\]` for centered display math.
  Dollar signs in prose remain currency.
- Use LaTeX for fractions, indices and operators. Escape HTML characters inside
  expressions, for example `&lt;` for a less-than sign.
- Use `aligned` or `gathered` to break long displays at meaningful points. Keep
  the KaTeX font families and the example's text-sized inline math.

## Verify

Open the file in a headless browser at desktop and phone widths in both themes.
Open every solution, confirm that inline and display math rendered, and check
for zero `.katex-error` elements or unrendered delimiters. Check that a direct
heading link lands below the header, and that wide formulas and tables scroll
within their containers without widening the page.
