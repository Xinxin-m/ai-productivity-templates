#!/usr/bin/env python3
"""End-to-end check of the demo page in headless Chromium (needs: pip install playwright && playwright install chromium).

    python3 tests/test_page.py

Builds the demo into a temporary folder, serves it, and drives the page: tabs, editing, reject, done tick, comments,
theme, a custom tab config, and the agent CLI (status, patch, export).
"""
import json
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

KIT = Path(__file__).resolve().parent.parent
DEMO = KIT / "demo"
failures = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  {detail}" if detail and not ok else ""))
    if not ok:
        failures.append(name)


def build(out, *extra):
    subprocess.run([sys.executable, str(KIT / "build_paper_diff.py"), "--old", str(DEMO / "base/paper.md"), "--new",
                    str(DEMO / "proposed/paper.md"), "--out", str(out), "--title", "Rain and Retail", *extra],
                   check=True, capture_output=True)


def cli(*args):
    return subprocess.run([sys.executable, str(KIT / "paper_diff_agent.py"), *args], check=True, capture_output=True, text=True).stdout


def sidecar(page):
    return json.loads(page.with_name(page.stem + ".edits.json").read_text())


def tab_counts(pg):
    return pg.evaluate("[...document.querySelectorAll('details.menu')].map(m=>[m.querySelector('summary').childNodes[0].textContent.trim(),"
                       "m.querySelector('summary .cnt').textContent.trim()])")


def main():
    with socket.socket() as sk:
        sk.bind(("127.0.0.1", 0))
        PORT = sk.getsockname()[1]
    tmp = Path(tempfile.mkdtemp())
    page = tmp / "paper.html"
    build(page)
    build(tmp / "custom.html", "--tabs", str(DEMO / "tabs.custom.json"))
    srv = subprocess.Popen([sys.executable, str(KIT / "serve_editable.py"), "--root", str(tmp), "--port", str(PORT)],
                           stdout=subprocess.DEVNULL)
    time.sleep(1)
    url = f"http://127.0.0.1:{PORT}/paper.html"
    try:
        with sync_playwright() as p:
            br = p.chromium.launch()
            pg = br.new_page(viewport={"width": 1440, "height": 900})
            errors = []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.goto(url)
            pg.wait_for_timeout(1000)

            counts = tab_counts(pg)
            check("default tabs Text/Tables/Figures with counts", counts == [["Text", "11"], ["Tables", "3"], ["Figures", "1"]], counts)
            pg.click('details.menu[data-page="tables"] summary')
            pg.click('details.menu[data-page="tables"] .mlist a >> nth=0')
            pg.wait_for_timeout(300)
            check("Tables tab shows tables only", pg.is_visible("#tables") and not pg.is_visible("#text"))
            pg.click('details.menu[data-page="figures"] summary')
            pg.click('details.menu[data-page="figures"] .mlist a >> nth=0')
            check("Figures tab shows an image", pg.is_visible("#figures img"))
            pg.click('details.menu[data-page="text"] summary')
            pg.click('details.menu[data-page="text"] a.mall')
            check("back on Text", pg.is_visible("#text"))

            row = pg.locator("#text .change").first
            unit = row.locator(".eu-r")
            unit.click()
            pg.keyboard.press("End")
            pg.keyboard.type(" Typed by the reader.")
            check("typed text is pink at once", row.locator("ins.me").count() > 0)
            check("proposed highlight stays while editing", row.locator("ins:not(.me)").count() > 0)
            check("no raw source shown", "$" not in row.inner_text())
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(1200)
            saved = sidecar(page)
            check("edit written to PAGE.edits.json", any("Typed by the reader" in u.get("text", "") for u in saved["units"].values()))
            pg.reload()
            pg.wait_for_timeout(1000)
            check("edit survives reload", "Typed by the reader" in pg.locator("#text .change").first.inner_text())

            pg.click('details.menu[data-page="tables"] summary')
            pg.click('details.menu[data-page="tables"] .mlist a >> nth=0')
            note = pg.locator("#tables .change").nth(2).locator(".eu-r").last
            note.click()
            pg.keyboard.press("End")
            pg.keyboard.type(" Checked.")
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(1200)
            pg.reload()
            pg.wait_for_timeout(1000)
            check("table note edit survives reload", "Checked." in pg.locator("#tables").inner_text())

            pg.click('details.menu[data-page="text"] summary')
            pg.click('details.menu[data-page="text"] a.mall')
            row2 = pg.locator("#text .change").nth(1)
            row2.locator(".side.new .hk").first.hover()
            row2.locator(".hk-x").first.click()
            check("reject marks the change", row2.locator(".hk.rej").count() > 0)
            pg.wait_for_timeout(1200)
            check("rejection saved in sidecar", len(sidecar(page).get("rejected", {})) > 0)

            row3 = pg.locator("#text .change").nth(2)
            row3.locator(".eu-r").hover()
            row3.locator(".rv-tick").first.click()
            check("done tick marks the block", "is-done" in (row3.get_attribute("class") or ""))
            pg.wait_for_timeout(1200)
            check("tick saved in sidecar", len(sidecar(page).get("reviewed", {})) > 0)

            row4 = pg.locator("#text .change").nth(3)
            row4.locator(".eu-r").hover()
            row4.locator(".eu-cm").first.click()
            pg.locator("#text .cm-t").last.fill("Check this number against the source file.")
            pg.wait_for_timeout(1500)
            check("comment saved", any(c["text"].startswith("Check this number") for v in sidecar(page)["comments"].values() for c in v))
            pg.locator("#text .cm-del").last.click()
            pg.wait_for_timeout(1500)
            check("comment deleted", not any(c["text"].startswith("Check this number") for v in sidecar(page)["comments"].values() for c in v))

            before = pg.evaluate("document.documentElement.getAttribute('data-theme')")
            pg.click("#theme")
            after = pg.evaluate("document.documentElement.getAttribute('data-theme')")
            check("theme toggles", before != after, (before, after))

            pg.goto(f"http://127.0.0.1:{PORT}/custom.html")
            pg.wait_for_timeout(1000)
            counts = tab_counts(pg)
            check("custom tab config renders", counts == [["Equations", "1"], ["Tables", "3"], ["Figures", "1"], ["Results", "3"],
                                                          ["Everything else", "7"]], counts)
            check("no page errors", not errors, errors)
            br.close()

        out = cli("status", str(page))
        check("agent status lists the reader's addition", "Typed by the reader" in out, out[:300])
        uid = next(i for i, u in sidecar(page)["units"].items() if "Typed by the reader" in u["text"])
        cli("patch", str(page), "--unit", uid, "--text", "Replacement text.", "--mode", "suggest", "--note", "test")
        check("patch writes PAGE.agent.json", json.loads((tmp / "paper.agent.json").read_text())["patches"][-1]["mode"] == "suggest")
        fresh = tmp / "fresh.html"
        build(fresh)
        exp = tmp / "export.md"
        cli("export", str(fresh), "--out", str(exp))
        check("export of an untouched page equals the proposed file", exp.read_text() == (DEMO / "proposed/paper.md").read_text())
        exp2 = tmp / "export2.md"
        cli("export", str(page), "--out", str(exp2))
        check("export carries the reader's edit", "Typed by the reader" in exp2.read_text())
    finally:
        srv.terminate()
    print("FAILED: " + ", ".join(failures) if failures else "ALL PASSED")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
