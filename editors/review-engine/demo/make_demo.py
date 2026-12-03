#!/usr/bin/env python3
"""Build a demo of the review engine, seeded with versions, comments and a staged slide.

    python3 demo/make_demo.py text [--out DIR]    a short Markdown text, three versions, four comments
    python3 demo/make_demo.py deck [--out DIR]    the market-maker deck from skills/slides, converted to an editable deck

Each run replaces the demo in DIR (default: a folder in your system temp directory), prints the command that serves it,
and never touches the originals. Names: "You" is the person reading, "Claude" is the agent.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
COLLAB = HERE.parent / "scripts" / "collab.py"
DECK_SOURCE = HERE.parents[2] / "skills" / "slides" / "examples" / "market-maker-day.html"


def run(*args):
    return subprocess.run([sys.executable, str(COLLAB), *map(str, args)], check=True, stdout=subprocess.PIPE, text=True).stdout


def stamp(path, ts):
    os.utime(path, (ts, ts))


def edit(text, pairs):
    for old, new in pairs:
        assert old in text, old
        text = text.replace(old, new)
    return text


def seed(doc, base_text, you_text, claude_text, comments, note, suffix, notes=()):
    """Base (oldest) -> your edit on disk -> Claude's agent pass. comments: (quote, text, claude reply or None, closed)."""
    shutil.rmtree(doc.parent / ".collab" / doc.name, ignore_errors=True)
    tmp = Path(tempfile.mkdtemp()); now = time.time()
    base = tmp / f"base{suffix}"
    base.write_text(base_text); stamp(base, now - 7200)
    doc.write_text(you_text); stamp(doc, now - 3600)
    run("init", doc, "--force", "--version", f"{base}:Base:first draft", "--author", "You", "--note", note)
    for quote, text, _, _ in comments:
        run("comment", doc, "--author", "You", "--quote", quote, "--text", text)
    for quote, text in notes:
        run("comment", doc, "--author", "Claude", "--quote", quote, "--text", text, "--kind", "note")
    work = json.loads(run("pass-start", doc, "--author", "Claude"))["work"]
    Path(work).write_text(claude_text)
    run("pass-apply", doc, "--author", "Claude")
    run("pass-finish", doc, "--note", "tightened the wording")
    open_comments = [c for c in json.loads(run("comments", doc)) if c.get("kind") != "note"]
    for c, (_, _, reply, _) in zip(open_comments, comments):
        if reply:
            run("reply", doc, "--id", c["id"], "--author", "Claude", "--text", reply, "--addressed")
    side = doc.parent / ".collab" / doc.name / "comments.json"
    data = json.loads(side.read_text())
    for c, (_, _, _, closed) in zip([c for c in data if c.get("kind") != "note"], comments):
        if closed:
            c.update(resolved=True, resolution="manual")
    side.write_text(json.dumps(data, indent=1))
    shutil.rmtree(tmp)
    return tmp


TEXT_V0 = """# Notes on a Small Harbor Town

## The harbor

The harbor sits at the end of a long road. Fishing boats leave before dawn and return when the light turns orange. The town has one bakery, one hardware store and a library that opens on Tuesdays.

Visitors often ask why the pier is so long. The answer is the tide: at low water the sea pulls back almost a kilometre, and the boats need somewhere to wait.

## The market

On Saturdays the square fills with stalls. People sell fish, cheese, wool socks and jars of plum jam. A cellist plays near the fountain and the dog from the hardware store sleeps under her chair.

The market closes at noon, a rule nobody remembers adopting. By one o'clock the square is empty again and the gulls take it back.

## The winter

Winters are quiet. Half the houses close their shutters, the ferry runs twice a week, and the lighthouse keeper writes long letters to her sister. Snow is rare but fog is common, and on foggy mornings the foghorn can be heard from the hills.
"""

TEXT_YOU = [
    ("The harbor sits at the end of a long road.", "The harbor lies at the end of a long, winding road."),
    ("a library that opens on Tuesdays", "a small library that opens on Tuesdays"),
    ("The answer is the tide:", "The answer is simple, the tide:"),
    ("the dog from the hardware store sleeps under her chair", "a dog sleeps under her chair"),
]
TEXT_CLAUDE = [
    ("The harbor lies at the end of a long, winding road.", "The harbor lies at the end of a winding road."),
    ("The answer is simple, the tide:", "The answer is the tide:"),
    ("The market closes at noon, a rule nobody remembers adopting.", "The market closes at noon."),
    ("Winters are quiet. Half the houses", "Winters are quiet and long. Half the houses"),
]
TEXT_COMMENTS = [
    ("Visitors often ask why the pier is so long", "Add one line on how long the pier is in metres.", "The pier is 840 m at low tide; added to the end of the paragraph.", False),
    ("The market closes at noon", "Is the market closing time worth its own sentence?", None, False),
    ("sleeps under her chair", "Maybe name the dog.", None, True),
    ("long letters to her sister", "Check whether the keeper is the same person mentioned earlier.", None, False),
]
TEXT_NOTES = [("The harbor lies", "Check the pier length against the tide table before the next pass."),
              ("The market closes", "Saturday market hours: confirm with the town office.")]


def build_text(out):
    doc = out / "harbor.md"
    seed(doc, TEXT_V0, edit(TEXT_V0, TEXT_YOU), edit(edit(TEXT_V0, TEXT_YOU), TEXT_CLAUDE), TEXT_COMMENTS,
         "edits for a modern reader", ".md", TEXT_NOTES)
    return doc


# (text in the deck, wording of the earlier first draft); the saved deck keeps the original wording
DECK_YOU = [("A basis point (bp) is 0.01% of price.", "A basis point is one hundredth of a percent."),
            ("Deeper Quotes Lost More Spread In Five Minutes", "Deeper Quotes Lost More Spread")]
DECK_CLAUDE = [("Markout measures the gain on a fill against a later midpoint.", "Markout is the gain on a fill measured against a later midpoint, in basis points."),
               ("Hedges made up 3.3% of fills and accounted for 77% of fees.", "Hedges were 3.3% of fills but 77% of fees.")]
DECK_COMMENTS = [
    ("Past ±800 XYZ", "Is 800 the limit in the simulator settings?", "Yes. The hedge threshold is 800 XYZ and a hedge returns the position to ±300; I added it to this slide.", False),
    ("Spread lost is the decline in mean markout", "Give one worked number here.", None, False),
    ("Equal-weight means across resting fills", "Fine as it is.", None, True),
    ("Resting fills earned $3,237", "Should this say how many fills?", None, False),
]
PROPOSED = ('<section data-slide="hedge-band" class="slide"><h2 class="title">A Wider Hedge Band Would Cut Fees</h2><div class="body"><div class="main">'
            '<ul class="lst"><li>Hedges were 3.3% of fills but 77% of fees.</li><li>Raising the band above ±800 XYZ means fewer hedges, with more inventory risk between them.</li>'
            '<li>Test the band in the simulator before changing the live limit.</li></ul></div></div></section>\n')


def build_deck(out):
    doc = out / "market-maker-day.html"
    converted = out / "converted.html"
    run("convert", DECK_SOURCE, "--out", converted)
    final = converted.read_text(); converted.unlink()
    # the converted deck is what you last saved; the base is the earlier first draft; Claude's pass edits the text after yours
    first_draft = edit(final, DECK_YOU)
    seed(doc, first_draft, final, edit(final, DECK_CLAUDE), DECK_COMMENTS, "added the month-high note", ".html")
    slide = out / "staged-slide.html"
    slide.write_text(PROPOSED)
    run("propose", doc, "--page", "6", "--mode", "insert", "--html", slide, "--author", "Claude", "--note", "staged for your approval")
    slide.unlink()
    return doc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("which", choices=("text", "deck"))
    ap.add_argument("--out", type=Path, help="folder for the demo (default: <system temp>/review-engine-demo-<which>)")
    args = ap.parse_args()
    out = (args.out or Path(tempfile.gettempdir()) / f"review-engine-demo-{args.which}").resolve()
    if args.which == "deck" and not DECK_SOURCE.exists():
        sys.exit(f"missing {DECK_SOURCE}: run this script from a full clone of the repository")
    out.mkdir(parents=True, exist_ok=True)
    doc = (build_text if args.which == "text" else build_deck)(out)
    print(f"built {doc}\nserve it with:\n  python3 {COLLAB} serve {doc}" + ("  # add ?show=changes&base=0 to the URL to see both rounds" if args.which == "text" else ""))


if __name__ == "__main__":
    main()
