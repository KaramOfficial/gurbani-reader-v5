import asyncio, json, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
import test_modes
from test_modes import browser, URL

FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
V2 = json.load(open(f"{FX}/ang1.v2.json"))
DUR = V2["duration"]
LINES = V2["lines"]   # per-line {start, end, ...} for Ang 1

async def route_fn(route):
    u = route.request.url
    if re.search(r"\.v[34]\.json", u):   # higher timing tiers absent in the harness -> chain falls to V2
        await route.fulfill(status=404, body=b""); return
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

def parse_t(s):
    m = re.match(r"(\d+):(\d+)", s or "")
    return int(m.group(1)) * 60 + int(m.group(2)) if m else -1

def line_at(t):
    for i, L in enumerate(LINES):
        if L["start"] <= t < L["end"]:
            return i
    return len(LINES) - 1

async def main():
    async with async_playwright() as pw:
        # 1 — the player bar exists and learns the track duration from the timings
        b, pg = await page(pw)
        bar = await pg.evaluate("() => !!document.getElementById('player')")
        dur = -1
        for _ in range(10):
            dur = await pg.evaluate("() => document.getElementById('tDur').textContent")
            if parse_t(dur) > 0: break
            await pg.wait_for_timeout(700)
        check("player: bar present, duration from the frozen table (~3:24)", bar and abs(parse_t(dur) - DUR) <= 2, (bar, dur))
        await b.close()

        # 2 — play advances the one clock; pause freezes it
        b, pg = await page(pw)
        await pg.click("#playBtn"); await pg.wait_for_timeout(1200)
        playing = await pg.evaluate("() => document.getElementById('pauseIcon').style.display !== 'none'")
        t1 = parse_t(await pg.evaluate("() => document.getElementById('tCur').textContent"))
        await pg.wait_for_timeout(2500)
        t2 = parse_t(await pg.evaluate("() => document.getElementById('tCur').textContent"))
        check("play: pause icon shows and position advances", playing and t2 >= t1 + 1, (playing, t1, t2))
        await pg.click("#playBtn"); await pg.wait_for_timeout(400)
        t3 = parse_t(await pg.evaluate("() => document.getElementById('tCur').textContent"))
        await pg.wait_for_timeout(1500)
        t4 = parse_t(await pg.evaluate("() => document.getElementById('tCur').textContent"))
        check("pause: position freezes", t3 == t4 and t3 > 0, (t3, t4))
        ms = await pg.evaluate("() => { const m = navigator.mediaSession && navigator.mediaSession.metadata; return m ? m.title : null; }")
        check("mediasession: metadata names the playing item", bool(ms), ms)
        await b.close()

        # 3 — a seek is a landing: position lands on the table, the head follows the seek rule
        b, pg = await page(pw)
        target = DUR * 0.25
        await pg.evaluate("""() => { const s = document.getElementById('seek'); s.value = 25; s.dispatchEvent(new Event('input', {bubbles:true})); s.dispatchEvent(new Event('change', {bubbles:true})); }""")
        await pg.wait_for_timeout(900)
        cur = parse_t(await pg.evaluate("() => document.getElementById('tCur').textContent"))
        head = await pg.evaluate("() => JSON.parse(localStorage.getItem('gr5-head'))")
        want_line = line_at(target)
        check("seek: position lands at 25% of the table", abs(cur - target) <= 6, (cur, target))
        check("seek: head follows to the line at that position", head and head.get('id') == 1 and head.get('l') == want_line, (head, want_line))
        await b.close()

        # 4 — follow-along (sentence): playback moves the focus line, and the head with it
        b, pg = await page(pw)
        await pg.click("#libraryBtn"); await pg.wait_for_timeout(400)
        await pg.evaluate("() => document.querySelector('#followSeg button[data-v=\"sentence\"]').click()")
        await pg.click("#sheetClose"); await pg.wait_for_timeout(300)
        mid = LINES[10]["start"] + 0.5
        await pg.evaluate("""(t) => { const s = document.getElementById('seek'); s.value = String(100 * t / %f); s.dispatchEvent(new Event('input', {bubbles:true})); s.dispatchEvent(new Event('change', {bubbles:true})); }""" % DUR, mid)
        await pg.wait_for_timeout(500)
        await pg.click("#playBtn"); await pg.wait_for_timeout(1800)
        cur_line = await pg.evaluate("() => { const l = document.querySelector('section[data-id=\"1\"] .line.current'); return l ? +l.dataset.l : -1; }")
        check("follow: the spoken line is the focus line while playing", cur_line >= 10, cur_line)
        await b.close()

        # 5 — a rate change never restarts the position (pitch mechanism swaps, position is continuous)
        b, pg = await page(pw)
        await pg.click("#playBtn"); await pg.wait_for_timeout(2500)
        before = parse_t(await pg.evaluate("() => document.getElementById('tCur').textContent"))
        await pg.select_option("#speed", "1.5"); await pg.wait_for_timeout(3000)
        after = parse_t(await pg.evaluate("() => document.getElementById('tCur').textContent"))
        check("rate: position is continuous across a speed change", before > 0 and after >= before, (before, after))
        await b.close()

        # 6 — double-tap a word plays from that line (the tap landing)
        b, pg = await page(pw)
        await pg.evaluate("() => { const l = document.querySelector('section[data-id=\"1\"] .line[data-l=\"14\"]'); l.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(400)
        await pg.dblclick("section[data-id=\"1\"] .line[data-l=\"14\"] .w >> nth=2")
        await pg.wait_for_timeout(1500)
        head = await pg.evaluate("() => JSON.parse(localStorage.getItem('gr5-head'))")
        check("double-tap: the head lands on the tapped line", head and head.get('l') == 14, head)
        await b.close()

    print("\n%d FAILURES" % len(fails) if fails else "\nALL PASS")
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
