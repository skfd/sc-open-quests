"""Drive the place pages of the site as published in docs/ and screenshot them (needs `pip install playwright`).

    python -m http.server 8765 --bind 127.0.0.1          # from the repo root, in another shell
    python tests/fixtures/places/check_site.py [out-dir] [port]

Reads the repo's own docs/data and docs/places (the name layer of 2026-11-25). World numbers come from
tests/fixtures/world/none/, which has no files, so every place without history says it has no count; the
world pages themselves are tests/fixtures/world/check_world.py's. Prints each page's console errors (a file
the browser could not load is expected there and not counted); exits 1 if there were any or a check failed.
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
out = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
out.mkdir(parents=True, exist_ok=True)
port = sys.argv[2] if len(sys.argv) > 2 else "8765"
BASE = f"http://127.0.0.1:{port}/docs/"
NONE = "world=../tests/fixtures/world/none/"   # no latest.json: the world host has nothing (the default here)
W = "world=../tests/fixtures/world/"             # a latest.json, and no place file for any place here
ON = "ca/ec52fcb974ff"
CA, ONTARIO, DE, BERLIN = "fb69d4cc8505", "ec52fcb974ff", "cb8f5e077a59", "dde0c4499445"
TORONTO, ANNEX, BLIND_RIVER = "cdeece264a53", "e723671a3bc2", "3550b7b198a7"
PAGES = [   # name, query, text that must be on the page
    ("city-unchanged", "city=toronto&pin=AddBusStopShelter,AddBenchBackrest", "Open quests over time in Toronto"),
    ("compare-unchanged", "view=compare&city=ottawa", "Cities compared"),
    ("places-root", "view=places", "Countries"),
    ("country-canada", f"place={CA}", "with history"),
    ("country-germany", f"place={DE}", "Berlin\nregion"),     # a region that is a city with history
    ("region-ontario", f"place={ONTARIO}", "with history"),
    ("city-toronto", f"place={TORONTO}&in={ON}", "Neighbourhoods and other parts of Toronto"),   # a place with history opens its city page
    ("part-annex", f"place={ANNEX}&in={ON}", "Quests in Annex"),
    ("part-annex-ticks", f"place={ANNEX}&in={ON}&base=none&on=AddBenchBackrest", "1 of"),
    ("no-world-host", f"place={BLIND_RIVER}&in={ON}", "Could not load Blind River's numbers"),
    ("no-world-file", f"{W}&place={BLIND_RIVER}&in={ON}", "The daily world count has no numbers for Blind River"),
    ("berlin", f"place={BERLIN}", "Open quests over time in Berlin"),
    ("not-found", "place=000000000000", "cannot find"),
]


def load_error(e):   # the browser's own line for a file that is not there
    return e.startswith("Failed to load resource")


failed = False
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1200, "height": 1400}, device_scale_factor=1)
    errors, requests = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: m.type == "error" and not load_error(m.text) and errors.append(m.text))
    page.on("request", lambda r: requests.append(r.url))
    for name, query, want in PAGES:
        errors.clear(); requests.clear()
        page.goto(f"{BASE}?{query if query.startswith('world=') else NONE + '&' + query}", wait_until="networkidle")
        page.mouse.wheel(0, 20000)   # the parts and children cards load as they near the screen
        page.wait_for_timeout(800)
        page.screenshot(path=str(out / f"{name}.png"), full_page=True)
        text = page.inner_text("main")
        ok = want in text and not errors
        failed |= not ok
        shards = sorted({u.split("/places/")[1] for u in requests if "/docs/places/" in u})
        print(("ok  " if ok else "FAIL"), name, page.url.split("?", 1)[1], "| places files:", shards)
        if not ok and want not in text:
            print("      wanted:", repr(want), "| page:", text[:300].replace("\n", " / "))
        for e in errors:
            print("     page error:", e)
        if name == "country-germany":
            print("     ", text[text.find("with history") - 12:][:200].replace("\n", " / "))
    # search: index names with no country chosen, then a country's places (accent-blind)
    page.goto(f"{BASE}?{NONE}&view=places", wait_until="networkidle")
    page.fill("#place-search", "ontar")
    page.wait_for_timeout(400)
    r1 = page.inner_text("#place-results")
    page.select_option("#place-scope", "DE")
    page.fill("#place-search", "kopenick")
    page.wait_for_timeout(1500)
    page.screenshot(path=str(out / "search-de.png"), full_page=False)
    r2 = page.inner_text("#place-results")
    page.select_option("#place-scope", "CA")
    page.fill("#place-search", "toront")
    page.wait_for_timeout(1500)
    r4 = page.inner_text("#place-results")
    page.fill("#place-search", "annex")
    page.wait_for_timeout(1500)
    r3 = page.inner_text("#place-results")
    page.screenshot(path=str(out / "search-ca.png"), full_page=False)
    page.click("#place-results a >> nth=0")
    page.wait_for_timeout(800)
    for label, got, want in [("index", r1, "Ontario"), ("de", r2, "Köpenick"),
                             ("ca city", r4, "Toronto\nhistory\n"),   # the chip is a city's, not its parts'
                             ("ca part", r3, "Annex\nneighbourhood\nToronto · Ontario · Canada")]:
        ok = want in got
        failed |= not ok
        print(("ok  " if ok else "FAIL"), "search", label, "|", got.replace("\n", " / ")[:160])
    print("after picking:", page.url.split("?", 1)[1], "| errors:", errors)
    failed |= bool(errors) or f"part={ANNEX}" not in page.url   # a part opens on its city's page
    browser.close()
sys.exit(1 if failed else 0)
