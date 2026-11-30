import asyncio, json, re, sys
import os as _os
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from test_modes import browser, URL, CH, JAPJI, V2, SILENT, check, fails
from playwright.async_api import async_playwright

# V5.5 gate (rewritten to the v5 surface per the SHIP-PLAN gate
# correction): the scenarios are the sync floor's own — settle pulls
# the household picture, R1 boot landing, one-write push rounds,
# R2 (a remote win never moves the screen), the §2.1 win rule
# (intent anchor, uncalibrated-cannot-displace), account isolation
# (§5.3 park/swap), and journal repair (§5.2). Transport is STUB4,
# the hostile-wire model carried over from the quarantined suites.
STUB4 = b"""
if(!window.firebase){
  window.__fakeDb = { docs: {}, listeners: {}, setCalls: 0, setCallsByUid: {}, hangNextSets: 0,
                      netOff: 0, netOn: 0, settingsSeen: null, persistenceSeen: false };
  window.__fakeUser = { uid: "uid-a", email: "a@example.com" };
  window.__fakeClock = 1900000000000;
  window.__fakeSnap = function(uid){ var d = window.__fakeDb.docs[uid] || null; return { exists: !!d, metadata: { hasPendingWrites: false, fromCache: false }, data: function(){ return d || {}; } }; };
  window.__fakeNotify = function(uid){ var s = window.__fakeSnap(uid); (window.__fakeDb.listeners[uid] || []).slice().forEach(function(cb){ cb(s); }); };
  var authFn = function(){ return {
    onAuthStateChanged: function(cb){ window.__authCb = cb; setTimeout(function(){ cb(window.__fakeUser); }, 0); },
    signInWithPopup: function(){ return Promise.resolve(); },
    signInWithRedirect: function(){ return Promise.resolve(); },
    signOut: function(){ window.__authCb(null); }
  }; };
  authFn.GoogleAuthProvider = function(){};
  var fsFn = function(){ return {
    settings: function(s){ window.__fakeDb.settingsSeen = s; },
    enablePersistence: function(o){ window.__fakeDb.persistenceSeen = o; return Promise.resolve(); },
    disableNetwork: function(){ window.__fakeDb.netOff++; return Promise.resolve(); },
    enableNetwork: function(){ window.__fakeDb.netOn++; return Promise.resolve(); },
    collection: function(){ return { doc: function(uid){ return {
      get: function(){ return Promise.resolve(window.__fakeSnap(uid)); },
      set: function(obj){ window.__fakeDb.setCalls++; window.__fakeDb.setCallsByUid[uid] = (window.__fakeDb.setCallsByUid[uid] || 0) + 1;
        if(window.__fakeDb.hangNextSets > 0){ window.__fakeDb.hangNextSets--; return new Promise(function(){}); }
        var cur = window.__fakeDb.docs[uid] || {}; for(var k in obj){ if(obj[k] === "__DELETE__") delete cur[k]; else cur[k] = obj[k]; } window.__fakeDb.docs[uid] = cur;
        window.__fakeNotify(uid); return Promise.resolve(); },
      onSnapshot: function(a, b, c){ var cb = (typeof a === 'function') ? a : b; (window.__fakeDb.listeners[uid] = window.__fakeDb.listeners[uid] || []).push(cb); setTimeout(function(){ cb(window.__fakeSnap(uid)); }, 0); return function(){}; }
    }; }}; }
  }; };
  fsFn.FieldValue = { serverTimestamp: function(){ window.__fakeClock += 1000; return window.__fakeClock; }, delete: function(){ return "__DELETE__"; } };
  window.firebase = { initializeApp: function(){}, auth: authFn, firestore: fsFn };
}
"""

def rec(mode, item, idx, actTs, soff="keep", dev="c-other", reason="jump"):
    r = {"v": 3, "mode": mode, "item": item, "idx": idx, "start": None,
         "actTs": actTs, "rawTs": actTs, "dev": dev, "reason": reason, "intentTs": actTs}
    if soff == "keep": r["soff"] = 4000
    return json.dumps(r)

def route_maker(seed_doc=None):
    async def route_fn(route):
        u = route.request.url
        if "firebasejs" in u:
            body = STUB4
            if seed_doc is not None:
                body += ("\nwindow.__fakeDb.docs['uid-a'] = " + json.dumps(seed_doc) + ";\n").encode()
            await route.fulfill(status=200, content_type="application/javascript", body=body); return
        m = re.search(r"chunk-(\d+-\d+)\.json", u)
        if m and m.group(1) in CH: await route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=CH[m.group(1)]); return
        if "japji_sahib.json" in u: await route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=JAPJI); return
        if re.search(r"ang\d+\.v2\.json", u): await route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=V2); return
        if u.endswith(".mp3"): await route.fulfill(status=200, headers={"Accept-Ranges": "bytes"}, content_type="audio/mpeg", body=SILENT); return
        if u.startswith("https://fonts.g"): await route.abort(); return
        await route.continue_()
    return route_fn

async def page(pw, seed_doc=None, ls_seed=None):
    b = await browser(pw)
    ctx = await b.new_context(viewport={"width": 412, "height": 880})
    pg = await ctx.new_page()
    if ls_seed:
        await pg.add_init_script("(() => { const s = %s; for (const k in s) localStorage.setItem(k, s[k]); })()" % json.dumps(ls_seed))
    await ctx.route("**/*", route_maker(seed_doc))
    await pg.goto(URL)
    await pg.wait_for_timeout(2500)
    return b, pg

async def head(pg):
    return await pg.evaluate("() => JSON.parse(localStorage.getItem('gr5-head'))")

async def jump_ang(pg, ang):
    # the app's own navigation door (the Ang sheet's Go calls the same
    # path; sheet mechanics are test_v51's subject, not this gate's)
    await pg.evaluate(f"() => openAng({ang})"); await pg.wait_for_timeout(1200)

async def main():
    async with async_playwright() as pw:
        # S1 — settle pulls the household picture; R1 lands on its latest section
        doc = {"sec_free": rec("ang", 300, 5, 1800000000000), "sec_free_at": 1900000000000,
               "sec_bani_japji": rec("bani", "japji", 12, 1800000100000), "sec_bani_japji_at": 1900000000000}
        b, pg = await page(pw, seed_doc=doc)
        h = await head(pg)
        check("S1 settle+R1: boot lands on the household latest (Japji, line 12)", h and h.get("kind") == "bani" and h.get("id") == "japji" and h.get("l") == 12, h)
        secs = await pg.evaluate("() => Object.keys(JSON.parse(localStorage.getItem('gr5ds/guest/sections') || '{}'))")
        check("S1: both pulled records live in the store", set(secs) == {"free", "bani:japji"}, secs)
        await b.close()

        # S2 — a local jump publishes in ONE round; a clean round does not happen
        b, pg = await page(pw, seed_doc=doc)
        await jump_ang(pg, 165)
        await pg.evaluate("() => syncPushSoon('flush')"); await pg.wait_for_timeout(3000)
        got = await pg.evaluate("() => ({ calls: window.__fakeDb.setCalls, free: JSON.parse(window.__fakeDb.docs['uid-a']['sec_free'] || 'null') })")
        check("S2 push: one round carried the jump to Ang 165", got["calls"] == 1 and got["free"] and got["free"].get("item") == 165, got)
        await pg.evaluate("() => syncPushSoon('flush')"); await pg.wait_for_timeout(2600)
        calls2 = await pg.evaluate("() => window.__fakeDb.setCalls")
        check("S2: nothing dirty -> no round", calls2 == 1, calls2)
        await b.close()

        # S3 — R2: a remote win updates the store but never moves the screen
        doc3 = {"sec_free": rec("ang", 100, 0, 1800000000000), "sec_free_at": 1900000000000}
        b, pg = await page(pw, seed_doc=doc3)
        await pg.evaluate("() => window.scrollBy(0, 2000)"); await pg.wait_for_timeout(500)
        y0 = await pg.evaluate("() => Math.round(window.scrollY)")
        await pg.evaluate("""() => {
          window.__fakeDb.docs['uid-a']['sec_free'] = %s;
          window.__fakeDb.docs['uid-a']['sec_free_at'] = 1900001000000;
          window.__fakeNotify('uid-a');
        }""" % json.dumps(rec("ang", 100, 40, 1850000000000)))
        await pg.wait_for_timeout(800)
        h = await head(pg)
        y1 = await pg.evaluate("() => Math.round(window.scrollY)")
        rc = await pg.evaluate("() => document.getElementById('recenterBtn').classList.contains('show')")
        check("S3 R2: store took the remote win (line 40)", h and h.get("id") == 100 and h.get("l") == 40, h)
        check("S3 R2: the screen did not move; Recenter offers the way", abs(y1 - y0) <= 5 and rc, (y0, y1, rc))
        await b.close()

        # S4 — the intent anchor: a republication of the abandoned place stays off
        doc4 = {"sec_free": rec("ang", 50, 10, 1800000000000), "sec_free_at": 1900000000000}
        b, pg = await page(pw, seed_doc=doc4)
        await jump_ang(pg, 60)
        await pg.evaluate("""() => {
          const jl = JSON.parse(localStorage.getItem('gr5ds/guest/journal') || '{}');
          const anch = (jl['free'] || []).filter(e => e.dead);
          const K = anch.length ? anch[anch.length - 1].actTs : 0;
          const R = { v: 3, mode: "ang", item: 50, idx: 10, start: null, actTs: K + 10000, rawTs: K + 10000, dev: "c-other", reason: "jump", intentTs: K + 10000, soff: 4000 };
          window.__fakeDb.docs['uid-a']['sec_free'] = JSON.stringify(R);
          window.__fakeNotify('uid-a');
        }""")
        await pg.wait_for_timeout(800)
        h = await head(pg)
        check("S4 anchor: the abandoned Ang 50 line 10 is not resurrected", h and h.get("id") == 60, h)
        await b.close()

        # S5 — an uncalibrated record never displaces a calibrated one
        doc5 = {"sec_free": rec("ang", 70, 3, 1800000000000), "sec_free_at": 1900000000000}
        b, pg = await page(pw, seed_doc=doc5)
        await pg.evaluate("""() => {
          const R = { v: 3, mode: "ang", item: 71, idx: 0, start: null, actTs: 990000000000000, rawTs: 990000000000000, dev: "c-other", reason: "jump", intentTs: 990000000000000 };
          window.__fakeDb.docs['uid-a']['sec_free'] = JSON.stringify(R);
          window.__fakeNotify('uid-a');
        }""")
        await pg.wait_for_timeout(800)
        h = await head(pg)
        check("S5: uncalibrated (no soff) cannot displace calibrated, whatever its clock claims", h and h.get("id") == 70 and h.get("l") == 3, h)
        await b.close()

        # S6 — account isolation: the swap parks one dataset and restores the other
        b, pg = await page(pw)
        await jump_ang(pg, 165)
        await pg.evaluate("() => syncPushSoon('flush')"); await pg.wait_for_timeout(3000)
        await pg.evaluate("() => window.__authCb({ uid: 'uid-b', email: 'b@example.com' })"); await pg.wait_for_timeout(1200)
        h = await head(pg)
        parked = await pg.evaluate("() => { const p = localStorage.getItem('gr5park/uid-a'); return p ? JSON.parse(p).sections.free.item : null; }")
        check("S6: uid-b starts on its own fresh place; uid-a's dataset is parked intact", h and h.get("id") == 1 and parked == 165, (h, parked))
        await pg.evaluate("() => window.__authCb({ uid: 'uid-a', email: 'a@example.com' })"); await pg.wait_for_timeout(1500)
        h = await head(pg)
        check("S6: returning to uid-a restores its place (Ang 165)", h and h.get("id") == 165, h)
        await b.close()

        # S7 — journal repair runs before the cloud comparison
        ds = {"sections": {"free": {"v": 3, "mode": "ang", "item": 90, "idx": 2, "start": None, "actTs": 1000, "rawTs": 1000, "dev": "c-x", "reason": "follow", "intentTs": 0}},
              "journal": {"free": [{"item": 90, "idx": 2, "actTs": 1000, "reason": "follow"}, {"item": 90, "idx": 9, "actTs": 2000, "reason": "follow"}]},
              "jumps": {}, "recent": {"section": "free", "actTs": 1000},
              "catalogue": {"list": [], "current": None, "deleted": {}, "undoArchive": None},
              "prefs": {"fontsize": 2, "appearance": "auto", "layout": "lines", "speed": 1, "follow": "off", "autoscroll": True},
              "meta": {"schemaV": 3}}
        doc7 = {"sec_bani_japji": rec("bani", "japji", 0, 500), "sec_bani_japji_at": 1900000000000}
        b, pg = await page(pw, seed_doc=doc7, ls_seed={"gr5park/uid-a": json.dumps(ds)})
        h = await head(pg)
        check("S7 journal repair: the head is restored to the journal's best line (9)", h and h.get("id") == 90 and h.get("l") == 9, h)
        await b.close()

    print("FAILURES:", fails if fails else "none")
    print("ALL PASS" if not fails else f"{len(fails)} FAILURES")

asyncio.run(main())
