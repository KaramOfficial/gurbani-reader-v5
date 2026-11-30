import asyncio, json, re, sys
import os as _os
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from test_modes import browser, URL, CH, JAPJI, V2, SILENT, check, fails, READER_DIR
from playwright.async_api import async_playwright

# V5.3 gate: search with the ORIGINAL Reader's UI (owner-ruled
# 2026-11-30) over the Pankti Search corpus. A hit must land ON the
# line — head set in the right section's own record, .current at the
# focus zone — for an Ang hit and for a Bani-only hit alike. The
# corpus served here is the project's real published index.
VS = "/home/hatch/workspace/gurbani-voice-search/data"
FXD = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "fixtures")
JAAP = open(f"{FXD}/jaap_sahib.json", "rb").read()

def clean(t):
    return " ".join(w.strip(";.,") for w in t.split() if w.strip(";.,"))

sh1 = json.load(open(f"{VS}/shard-0001-0100.json"))
ANG_ROW = [r for r in sh1 if r.get("a") == 1 and "ਸੋਚੈ" in r["t"]][0]
sb = json.load(open(f"{VS}/shard-banis.json"))
JAAP_ROW = [r for r in sb if r.get("b") == "jaap" and r.get("l", 0) >= 20 and len(r["t"].split()) >= 6][0]

async def route_fn(route):
    u = route.request.url
    if "gurbani-voice-search/data/" in u:
        fn = u.split("/")[-1].split("?")[0]
        fp = f"{VS}/{fn}"
        if _os.path.isfile(fp):
            await route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=open(fp, "rb").read()); return
        await route.fulfill(status=404, body=b""); return
    m = re.search(r"chunk-(\d+-\d+)\.json", u)
    if m and m.group(1) in CH: await route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=CH[m.group(1)]); return
    if "japji_sahib.json" in u: await route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=JAPJI); return
    if "jaap_sahib.json" in u: await route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=JAAP); return
    if re.search(r"ang\d+\.v2\.json", u): await route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=V2); return
    if "firebasejs" in u:
        rel = u.split("firebasejs/")[1].split("?")[0]; fp = f"{READER_DIR}/firebasejs/{rel}"
        if _os.path.isfile(fp): await route.fulfill(status=200, content_type="application/javascript", body=open(fp, "rb").read()); return
        await route.fulfill(status=404, body=b""); return
    if u.endswith(".mp3"): await route.fulfill(status=200, headers={"Accept-Ranges": "bytes"}, content_type="audio/mpeg", body=SILENT); return
    if u.startswith("https://fonts.g"): await route.abort(); return
    await route.continue_()

async def page(pw):
    b = await browser(pw)
    ctx = await b.new_context(viewport={"width": 412, "height": 880})
    pg = await ctx.new_page()
    await ctx.route("**/*", route_fn)
    await pg.goto(URL)
    await pg.wait_for_timeout(2500)
    return b, pg

async def search_and_tap(pg, query, want_text):
    await pg.click("#searchBtn"); await pg.wait_for_timeout(600)
    await pg.fill("#searchInput", query)
    await pg.wait_for_selector(".search-hit", timeout=30000)
    await pg.wait_for_timeout(400)
    hits = await pg.query_selector_all(".search-hit")
    for h in hits:
        t = await h.query_selector(".sh-text")
        if t and clean(await t.inner_text()) == clean(want_text):
            await h.click(); return True
    return False

async def main():
    async with async_playwright() as pw:
        # S1 — Ang hit lands ON the line (head + .current at the focus zone)
        b, pg = await page(pw)
        q = " ".join(ANG_ROW["t"].split()[:4])
        ok = await search_and_tap(pg, q, ANG_ROW["t"])
        await pg.wait_for_timeout(1500)
        head = await pg.evaluate("() => JSON.parse(localStorage.getItem('gr5-head'))")
        check("S1: the Ang hit is tappable in the original Reader's search UI", ok)
        check("S1: head = the hit's own line (Ang 1, line %d)" % ANG_ROW["l"],
              head and head.get("kind") == "ang" and head.get("id") == ANG_ROW["a"] and head.get("l") == ANG_ROW["l"], head)
        got = await pg.evaluate("""() => { const l = document.querySelector('section[data-id="1"] .line[data-l="%d"]'); if(!l) return null; const r = l.getBoundingClientRect(); return { cur: l.classList.contains('current'), top: Math.round(r.top) }; }""" % ANG_ROW["l"])
        tb = await pg.evaluate("() => document.getElementById('topbar').offsetHeight")
        check("S1: the line sits .current at the focus zone", bool(got and got["cur"] and abs(got["top"] - (tb + 84)) < 90), (got, tb))
        await b.close()

        # S2 — a Bani-only hit lands in the Bani's own section record
        b, pg = await page(pw)
        q = " ".join(JAAP_ROW["t"].split()[:4])
        ok = await search_and_tap(pg, q, JAAP_ROW["t"])
        await pg.wait_for_timeout(1500)
        head = await pg.evaluate("() => JSON.parse(localStorage.getItem('gr5-head'))")
        check("S2: the Jaap hit is tappable", ok)
        check("S2: head = Jaap Sahib's own line %d" % JAAP_ROW["l"],
              head and head.get("kind") == "bani" and head.get("id") == "jaap" and head.get("l") == JAAP_ROW["l"], head)
        cur = await pg.evaluate("""() => { const l = document.querySelector('section[data-kind="bani"] .line[data-l="%d"]'); return !!l && l.classList.contains('current'); }""" % JAAP_ROW["l"])
        check("S2: the Bani line is .current", cur)
        await b.close()

        # S3 — a nonsense query is answered honestly, sheet stays usable
        b, pg = await page(pw)
        await pg.click("#searchBtn"); await pg.wait_for_timeout(600)
        await pg.fill("#searchInput", "zzzz qqqq xxxx wwww")
        await pg.wait_for_timeout(4000)
        st = await pg.evaluate("() => document.getElementById('searchStatus').textContent")
        check("S3: nonsense gets 'no match / best guesses', never a fake hit", ("No match" in st) or ("Best guesses" in st) or ("couldn't" in st), st)
        await b.close()

    print("FAILURES:", fails if fails else "none")
    print("ALL PASS" if not fails else f"{len(fails)} FAILURES")

asyncio.run(main())
