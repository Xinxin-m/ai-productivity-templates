#!/usr/bin/env python3
"""Seed dickens.md with a three-version history so the page opens on round 3.

v0 Base: the original text. v1 You: eight targeted edits, two bracketed notes, comments.
v2 Claude: changes, two side notes, replies to the comments. Each run replaces .collab/dickens.md/.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
COLLAB = HERE.parent / "collab" / "collab.py"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("doc", nargs="?", type=Path, default=HERE / "dickens.md", help="document to seed (default: dickens.md here)")
DOC = parser.parse_args().doc

V1 = """# A Christmas Carol

## Stave One: Marley's Ghost

Marley was dead: to begin with. There is no doubt whatever about that. The register of his burial was signed by the clergyman, the clerk, the undertaker, and the chief mourner. Scrooge signed it: and Scrooge's name was good upon 'Change, for anything he chose to put his hand to. Old Marley was as dead as a door-nail.

Mind! I don't mean to say that I know, of my own knowledge, what there is particularly dead about a door-nail. I might have been inclined, myself, to regard a coffin-nail as the deadest piece of ironmongery in the trade. But the wisdom of our ancestors is in the simile; and my unhallowed hands shall not disturb it, or the Country's done for. You will therefore permit me to repeat, emphatically, that Marley was as dead as a door-nail.

Scrooge knew he was dead? Of course he did. How could it be otherwise? Scrooge and he were partners for I don't know how many years. Scrooge was his sole executor, his sole administrator, his sole assign, his sole residuary legatee, his sole friend, and sole mourner. And even Scrooge was not so dreadfully cut up by the sad event, but that he was an excellent man of business on the very day of the funeral, and solemnised it with an undoubted bargain.

The mention of Marley's funeral brings me back to the point I started from. There is no doubt that Marley was dead. This must be distinctly understood, or nothing wonderful can come of the story I am going to relate. If we were not perfectly convinced that Hamlet's Father died before the play began, there would be nothing more remarkable in his taking a stroll at night, in an easterly wind, upon his own ramparts, than there would be in any other middle-aged gentleman rashly turning out after dark in a breezy spot--say Saint Paul's Churchyard for instance--literally to astonish his son's weak mind.

Scrooge never painted out Old Marley's name. There it stood, years afterwards, above the warehouse door: Scrooge and Marley. The firm was known as Scrooge and Marley. Sometimes people new to the business called Scrooge Scrooge, and sometimes Marley, but he answered to both names. It was all the same to him.

Oh! But he was a tight-fisted hand at the grind-stone, Scrooge! a squeezing, wrenching, grasping, scraping, clutching, covetous, old sinner! Hard and sharp as flint, from which no steel had ever struck out generous fire; secret, and self-contained, and solitary as an oyster. The cold within him froze his old features, nipped his pointed nose, shrivelled his cheek, stiffened his gait; made his eyes red, his thin lips blue; and spoke out shrewdly in his grating voice. A frosty rime was on his head, and on his eyebrows, and his wiry chin. He carried his own low temperature always about with him; he iced his office in the dog-days; and didn't thaw it one degree at Christmas.
"""

# You: eight targeted edits (word swaps, one cut, one added sentence, two bracketed notes).
V2 = V1
for old, new in [
    ("good upon 'Change, for", "good on the Exchange, for"),
    ("deadest piece of ironmongery in", "deadest piece of hardware in"),
    ("what there is particularly dead about a door-nail. I might", "what there is particularly dead about a door-nail. [is 'door-nail' clear to a modern reader?] I might"),
    ("Of course he did. How could it be otherwise? Scrooge and", "Of course he did. Scrooge and"),
    ("his sole friend, and sole mourner. And even", "his sole friend, and sole mourner. [too long, split?] And even"),
    ("and solemnised it with", "and celebrated it with"),
    ("can come of the story I am going to relate. If we", "can come of the story I am going to relate. Please keep that in mind. If we"),
    ("It was all the same to him.", "It made no difference to him."),
]:
    assert old in V2, old[:40]
    V2 = V2.replace(old, new)

# Claude: six focused changes that answer the notes and comments.
V3 = V2
for old, new in [
    ("Scrooge signed it: and", "Scrooge signed it, and"),
    ("a door-nail. [is 'door-nail' clear to a modern reader?] I might", "a door-nail (the plate a door-knocker strikes). I might"),
    ("his sole executor, his sole administrator, his sole assign, his sole residuary legatee, his sole friend, and sole mourner. [too long, split?] And even", "his sole executor, administrator and heir. He was also his sole friend and sole mourner. And even"),
    ("rashly turning out after dark in a breezy spot--say Saint Paul's Churchyard for instance--literally to astonish", "going out after dark to a windy spot, say Saint Paul's Churchyard, just to astonish"),
    ("Hamlet's Father", "Hamlet's father"),
    ("The firm was known as Scrooge and Marley. Sometimes", "Sometimes"),
]:
    assert old in V3, old[:40]
    V3 = V3.replace(old, new)

BANNER = "Round 3. Green = Claude's changes, gray struck = removed. Pink = yours, blue = notes from Claude. Click any paragraph to edit."
NOTES = [
    ("a door-nail (the plate", "N1. Answered your bracket on the door-nail: added a short gloss of what a door-nail is, because the joke only works if the reader knows it is a dead, hammered-flat object. The repeat in the next paragraph stays, as the narrator says so himself."),
    ("his sole executor, administrator", "N2. Split the long list in two sentences and shared the word \"sole\" across the first three roles. The list is still a pile-up, which is the joke, but it now takes one breath less."),
]
COMMENTS = [  # (quote, text, claude reply)
    ("died before the play began", "The Hamlet comparison is the most dated reference. Keep it? Say the point more plainly.", "done: kept Hamlet but cut the dashes and \"rashly turning out\" so the sentence is half as long."),
    ("his sole friend and sole mourner", "Too heavy a list for a modern reader? Maybe three roles are enough.", "done: now two short sentences, first three roles together, friend and mourner after."),
    ("a door-nail (the plate", "Is the door-nail joke needed twice in a row? It feels like a repeat.", "working on it: the gloss is in; checking whether a footnote reads better than the bracket."),
]

def run(*args):
    subprocess.run([sys.executable, str(COLLAB), *args], check=True, stdout=subprocess.DEVNULL)

def stamp(path, ts):
    os.utime(path, (ts, ts))

def main():
    shutil.rmtree(DOC.parent / ".collab" / DOC.name, ignore_errors=True)
    tmp = Path(tempfile.mkdtemp())
    now = time.time()
    (tmp / "v1.md").write_text(V1); stamp(tmp / "v1.md", now - 7200)
    (tmp / "v2.md").write_text(V2); stamp(tmp / "v2.md", now - 3600)
    DOC.write_text(V3); stamp(DOC, now - 600)
    run("init", str(DOC), "--force", "--version", f"{tmp / 'v1.md'}:Base:Dickens original, 1843", "--version", f"{tmp / 'v2.md'}:You:targeted edits and two bracketed notes", "--author", "Claude", "--note", "answered the notes and comments")
    for quote, text, _ in COMMENTS:
        run("comment", str(DOC), "--author", "You", "--quote", quote, "--text", text)
    ids = [c["id"] for c in json.loads(subprocess.check_output([sys.executable, str(COLLAB), "comments", str(DOC)]))]
    for cid, (_, _, reply) in zip(ids, COMMENTS):
        run("reply", str(DOC), "--id", cid, "--author", "Claude", "--text", reply)
    for quote, text in NOTES:
        run("comment", str(DOC), "--author", "Claude", "--quote", quote, "--text", text, "--kind", "note")
    side = DOC.parent / ".collab" / DOC.name
    (side / "banner.txt").write_text(BANNER)
    (side / "highlights.json").write_text(json.dumps(["wisdom of our ancestors", "sole mourner"]))
    print("seeded", DOC)

main()
