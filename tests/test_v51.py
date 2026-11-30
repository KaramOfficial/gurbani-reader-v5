import asyncio, json, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
import test_modes
from test_modes import browser, URL, CH, JAPJI

FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
JAAP = open(f"{FX}/jaap_sahib.json", "rb").read()
TAV = open(f"{FX}/tav_prasad_savaiye.json", "rb").read()

async def route_fn(route):
    u = route.request.url
    if "jaap_sahib.json" in u:
        await route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=JAAP); return
    if "tav_prasad_savaiye.json" in u:
        await route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=TAV); return
    await test_modes.route_fn(route)

async def page(pw, seed=None, url=URL):
    b = await browser(pw)
    ctx = await b.new_context(viewport={"width": 412, "height": 880})
    pg = await ctx.new_page()
    if seed:
        await pg.add_init_script("(() => { const s = %s; for (const k in s) localStorage.setItem(k, s[k]); })()" % json.dumps(seed))
    await pg.route("**/*", route_fn)
    await pg.goto(url)
    await pg.wait_for_timeout(2500)
    return b, pg

fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + ((" | " + str(extra)) if extra else ""))
    if not cond: fails.append(name)

async def scroll_to_bottom(pg, times=1):
    for _ in range(times):
        await pg.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
        await pg.wait_for_timeout(700)

async def main():
    async with async_playwright() as pw:
        # 1 — boot on Ang 1: lines render, Mool Mantar stands alone, head at line 0
        b, pg = await page(pw)
        n = await pg.evaluate("() => document.querySelectorAll('section[data-kind=\"ang\"][data-id=\"1\"] .line').length")
        mool = await pg.evaluate("() => { const l = document.querySelector('section[data-id=\"1\"] .line[data-l=\"0\"]'); return l ? { mool: l.classList.contains('mool'), ik: !!l.querySelector('.w.ik'), cur: l.classList.contains('current') } : null; }")
        check("boot: Ang 1 renders lines", n > 20, n)
        check("boot: line 0 is the Mool Mantar line (.mool + .ik + .current)", bool(mool and mool['mool'] and mool['ik'] and mool['cur']), mool)
        await b.close()

        # 2 — stream continuation + windowing cap
        b, pg = await page(pw)
        await scroll_to_bottom(pg, 14)
        secs = await pg.evaluate("() => Array.from(document.querySelectorAll('main section')).map(s => +s.dataset.id)")
        live = await pg.evaluate("() => document.querySelectorAll('main section').length")
        spacers = await pg.evaluate("() => document.querySelectorAll('main .spacer').length")
        check("stream: scrolling loads following Angs", max(secs) >= 6 if secs else False, secs)
        check("windowing: live sections capped at 9, older become spacers", live <= 9 and spacers >= 1, (live, spacers))
        await b.close()

        # 3 — Ang jump sets the head (persisted) and the pager
        b, pg = await page(pw)
        await pg.click("#angIsland"); await pg.wait_for_timeout(400)
        await pg.fill("#angInput", "165"); await pg.click("#angGo"); await pg.wait_for_timeout(1500)
        cur = await pg.evaluate("() => document.getElementById('angIsland').textContent")
        head = await pg.evaluate("() => JSON.parse(localStorage.getItem('gr5-head'))")
        check("jump: pager shows Ang 165", "165" in cur, cur)
        check("jump: head persisted {ang,165,0}", head and head.get('kind') == 'ang' and head.get('id') == 165 and head.get('l') == 0, head)
        await b.close()

        # 4 — deep-link landing puts the line in focus (.current at the focus zone)
        b, pg = await page(pw, url=URL + "?ang=250&line=10")
        await pg.wait_for_timeout(800)
        got = await pg.evaluate("() => { const l = document.querySelector('section[data-id=\"250\"] .line[data-l=\"10\"]'); if(!l) return null; const r = l.getBoundingClientRect(); return { cur: l.classList.contains('current'), top: Math.round(r.top) }; }")
        tb = await pg.evaluate("() => document.getElementById('topbar').offsetHeight")
        check("deep link: line 10 of Ang 250 is .current at the focus zone", bool(got and got['cur'] and abs(got['top'] - (tb + 14)) < 90), (got, tb))
        await b.close()

        # 5 — Bani open + Nitnem chain continuation (Japji -> Jaap in one stream)
        b, pg = await page(pw)
        await pg.click("#libraryBtn"); await pg.wait_for_timeout(400)
        await pg.evaluate("() => { const bs = Array.from(document.querySelectorAll('#baniList .lib-item')); bs[0].click(); }")
        await pg.wait_for_timeout(1500)
        nlines = await pg.evaluate("() => document.querySelectorAll('section[data-kind=\"bani\"][data-id=\"japji\"] .line').length")
        sub = await pg.evaluate("() => document.getElementById('brandSub').textContent")
        check("bani: Japji opens with its lines", nlines > 300, nlines)
        check("bani: brand sub names Japji Sahib", "ਜਪੁਜੀ ਸਾਹਿਬ" in sub, sub)
        chained = False
        for _ in range(16):
            await scroll_to_bottom(pg, 1)
            chained = await pg.evaluate("() => !!document.querySelector('section[data-kind=\"bani\"][data-id=\"jaap\"]')")
            if chained: break
        check("chain: scrolling past Japji's end flows into Jaap Sahib", chained)
        await b.close()

        # 6 — settings persist (size, night, paragraph)
        b, pg = await page(pw)
        await pg.click("#libraryBtn"); await pg.wait_for_timeout(400)
        fs0 = await pg.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--reader-fs').trim()")
        await pg.click("#fontUp"); await pg.wait_for_timeout(200)
        fs1 = await pg.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--reader-fs').trim()")
        await pg.evaluate("() => document.querySelector('#apprSeg button[data-v=\"night\"]').click()")
        await pg.evaluate("() => document.querySelector('#layoutSeg button[data-v=\"para\"]').click()")
        await pg.wait_for_timeout(200)
        st = await pg.evaluate("() => ({ night: document.documentElement.classList.contains('night'), para: document.body.classList.contains('para'), appr: JSON.parse(localStorage.getItem('gr5-appr')), layout: JSON.parse(localStorage.getItem('gr5-layout')) })")
        check("settings: text size steps up", fs0 != fs1, (fs0, fs1))
        check("settings: night + paragraph apply and persist", st['night'] and st['para'] and st['appr'] == 'night' and st['layout'] == 'para', st)
        await b.close()

        # 7 — Recenter: head off-screen shows the island; tapping returns to the head line
        b, pg = await page(pw, url=URL + "?ang=100&line=0")
        await pg.evaluate("() => window.scrollBy(0, 2400)"); await pg.wait_for_timeout(600)
        vis = await pg.evaluate("() => document.getElementById('recenterBtn').classList.contains('show')")
        check("recenter: island shows when the head is off-screen", vis)
        await pg.click("#recenterBtn"); await pg.wait_for_timeout(900)
        back = await pg.evaluate("() => { const l = document.querySelector('section[data-id=\"100\"] .line[data-l=\"0\"]'); if(!l) return null; const r = l.getBoundingClientRect(); return Math.round(r.top); }")
        tb = await pg.evaluate("() => document.getElementById('topbar').offsetHeight")
        check("recenter: tap returns the head line to the focus zone", back is not None and abs(back - (tb + 14)) < 90, (back, tb))
        await b.close()

        # 8 — jump history: undo/redo across landings
        b, pg = await page(pw)
        await pg.click("#angIsland"); await pg.wait_for_timeout(300)
        await pg.fill("#angInput", "50"); await pg.click("#angGo"); await pg.wait_for_timeout(1200)
        await pg.click("#angIsland"); await pg.wait_for_timeout(300)
        await pg.fill("#angInput", "60"); await pg.click("#angGo"); await pg.wait_for_timeout(1200)
        undo_on = await pg.evaluate("() => document.getElementById('jumpUndo').classList.contains('show')")
        await pg.click("#jumpUndo"); await pg.wait_for_timeout(1200)
        h1 = await pg.evaluate("() => JSON.parse(localStorage.getItem('gr5-head'))")
        await pg.click("#jumpRedo"); await pg.wait_for_timeout(1200)
        h2 = await pg.evaluate("() => JSON.parse(localStorage.getItem('gr5-head'))")
        check("history: undo offered after two jumps", undo_on)
        check("history: undo returns the head to Ang 50, redo to Ang 60", h1 and h1.get('id') == 50 and h2 and h2.get('id') == 60, (h1, h2))
        await b.close()

        # 9 — row 71: a manual scroll does no per-frame work (gBCR + writes counted)
        b, pg = await page(pw)
        await scroll_to_bottom(pg, 4)   # preload rendered content
        await pg.evaluate("""() => {
          window.__perf = { gbcr: 0, writes: 0 };
          const o = Element.prototype.getBoundingClientRect;
          Element.prototype.getBoundingClientRect = function(){ window.__perf.gbcr++; return o.call(this); };
          const s = Storage.prototype.setItem;
          /* row 71 governs the APP's scroll path (§10.10). The Firestore
             SDK's own housekeeping keys (firestore_*, firebase:*) are the
             platform's, not the app's — excluded by namespace, by name. */
          Storage.prototype.setItem = function(k, v){ if(!/^(firestore_|firebase:)/.test(k)) window.__perf.writes++; return s.call(this, k, v); };
          window.__perf._o = o; window.__perf._s = s;
        }""")
        await pg.evaluate("""async () => {
          const t0 = performance.now();
          await new Promise(res => {
            const step = (now) => {
              const ph = (now - t0) % 4000;
              const y = ph < 2000 ? (ph / 2000) * 2200 : 2200 - ((ph - 2000) / 2000) * 2200;
              window.scrollTo(0, y);
              if (now - t0 < 8000) requestAnimationFrame(step); else res();
            };
            requestAnimationFrame(step);
          });
        }""")
        await pg.wait_for_timeout(600)   # final settle
        perf = await pg.evaluate("() => window.__perf")
        check("row71: per-frame layout reads stay at settle levels (<=300 / 8s fling)", perf['gbcr'] <= 300, perf)
        check("row71: zero storage writes during a manual scroll", perf['writes'] == 0, perf)
        await b.close()

    print("\n%d FAILURES" % len(fails) if fails else "\nALL PASS")
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
