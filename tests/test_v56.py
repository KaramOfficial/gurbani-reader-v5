import asyncio, json, re, sys
import os as _os
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from test_modes import browser, URL, CH, JAPJI, V2, SILENT, check, fails
from playwright.async_api import async_playwright

# V5.6 gate: presence + the playback lease (design §2.3, §2.7) on the
# v5 surface. Transport is STUB5 — STUB4 grown a devices subcollection
# plus the legacy single-doc presence shape for the F9 transition.
STUB5 = b"""
if(!window.firebase){
  window.__fakeDb = { docs: {}, listeners: {}, presDocs: {}, presDocListeners: {}, presColl: {}, presListeners: {}, presCollListeners: {}, setCalls: 0, presSetCalls: 0, hangNextSets: 0, failNextSets: 0, failCode: null };
  window.__fakeUser = { uid: "uid-a", email: "a@example.com" };
  window.__fakeClock = 1900000000000;
  function fakeSnapOf(uid){ var d = window.__fakeDb.docs[uid] || null; return { exists: !!d, metadata: { hasPendingWrites: false, fromCache: false }, data: function(){ return d || {}; } }; }
  function fakeNotify(uid){ var s = fakeSnapOf(uid); (window.__fakeDb.listeners[uid] || []).slice().forEach(function(cb){ cb(s); }); }
  window.__fakeSnap = fakeSnapOf; window.__fakeNotify = fakeNotify;
  function presDocSnap(uid, cid){ var d = (window.__fakeDb.presColl[uid] || {})[cid] || null; return { exists: !!d, id: cid, metadata: { hasPendingWrites: false, fromCache: false }, data: function(){ return d || {}; } }; }
  function presCollSnap(uid){ var docs = []; var m = window.__fakeDb.presColl[uid] || {}; for(var cid in m){ docs.push(presDocSnap(uid, cid)); } return { docs: docs, forEach: function(fn){ docs.forEach(fn); } }; }
  function presNotifyColl(uid){ var s = presCollSnap(uid); (window.__fakeDb.presCollListeners[uid] || []).slice().forEach(function(cb){ cb(s); }); }
  window.__presNotify = presNotifyColl;
  window.__presSet = function(uid, cid, entry){ (window.__fakeDb.presColl[uid] = window.__fakeDb.presColl[uid] || {})[cid] = entry; presNotifyColl(uid); };
  function devicesColl(uid){
    return {
      doc: function(cid){ return {
        set: function(obj, opts){ window.__fakeDb.presSetCalls++;
          var m = (window.__fakeDb.presColl[uid] = window.__fakeDb.presColl[uid] || {});
          if(opts && opts.merge){ var cur = m[cid] || {}; for(var k in obj) cur[k] = obj[k]; m[cid] = cur; }
          else m[cid] = obj;
          presNotifyColl(uid); return Promise.resolve(); },
        get: function(){ return Promise.resolve(presDocSnap(uid, cid)); },
        onSnapshot: function(cb){ setTimeout(function(){ cb(presDocSnap(uid, cid)); }, 0); return function(){}; }
      }; },
      onSnapshot: function(cb){ (window.__fakeDb.presCollListeners[uid] = window.__fakeDb.presCollListeners[uid] || []).push(cb); setTimeout(function(){ cb(presCollSnap(uid)); }, 0); return function(){}; }
    };
  }
  var authFn = function(){ return {
    onAuthStateChanged: function(cb){ window.__authCb = cb; setTimeout(function(){ cb(window.__fakeUser); }, 0); },
    signInWithPopup: function(){ return Promise.resolve(); },
    signInWithRedirect: function(){ return Promise.resolve(); },
    signOut: function(){ window.__authCb(null); }
  }; };
  authFn.GoogleAuthProvider = function(){};
  var fsFn = function(){ return {
    settings: function(){}, enablePersistence: function(){ return Promise.resolve(); },
    disableNetwork: function(){ return Promise.resolve(); }, enableNetwork: function(){ return Promise.resolve(); },
    collection: function(name){ return { doc: function(uid){
      if(name === "presence") return {
        get: function(){ return Promise.resolve(fakeSnapOf(uid)); },
        set: function(obj){ var cur = window.__fakeDb.presDocs[uid] || {}; for(var k in obj) cur[k] = obj[k]; window.__fakeDb.presDocs[uid] = cur; (window.__fakeDb.presDocListeners[uid] || []).slice().forEach(function(cb){ cb({ exists: true, data: function(){ return window.__fakeDb.presDocs[uid] || {}; } }); }); return Promise.resolve(); },
        onSnapshot: function(a, b){ var cb = (typeof a === 'function') ? a : b; (window.__fakeDb.presDocListeners[uid] = window.__fakeDb.presDocListeners[uid] || []).push(cb); setTimeout(function(){ cb({ exists: !!window.__fakeDb.presDocs[uid], data: function(){ return window.__fakeDb.presDocs[uid] || {}; } }); }, 0); return function(){}; },
        collection: function(sub){ return devicesColl(uid); }
      };
      return {
        get: function(){ return Promise.resolve(fakeSnapOf(uid)); },
        set: function(obj){ window.__fakeDb.setCalls++;
          if(window.__fakeDb.failNextSets > 0){ window.__fakeDb.failNextSets--; return Promise.reject({ code: "unavailable" }); }
          if(window.__fakeDb.hangNextSets > 0){ window.__fakeDb.hangNextSets--; return new Promise(function(){}); }
          var cur = window.__fakeDb.docs[uid] || {}; for(var k in obj){ if(obj[k] === "__DELETE__") delete cur[k]; else cur[k] = obj[k]; } window.__fakeDb.docs[uid] = cur;
          fakeNotify(uid); return Promise.resolve(); },
        onSnapshot: function(a, b){ var cb = (typeof a === 'function') ? a : b; (window.__fakeDb.listeners[uid] = window.__fakeDb.listeners[uid] || []).push(cb); setTimeout(function(){ cb(fakeSnapOf(uid)); }, 0); return function(){}; }
      };
    } }; }
  }; };
  fsFn.FieldValue = { serverTimestamp: function(){ window.__fakeClock += 1000; return window.__fakeClock; }, delete: function(){ return "__DELETE__"; } };
  window.firebase = { initializeApp: function(){}, auth: authFn, firestore: fsFn };
}
"""


def rec(mode, item, idx, actTs):
    return json.dumps({"v": 3, "mode": mode, "item": item, "idx": idx, "start": None,
                       "actTs": actTs, "rawTs": actTs, "dev": "c-other", "reason": "jump", "intentTs": actTs, "soff": 4000})
SEED = {"sec_free": rec("ang", 1, 0, 1800000000000), "sec_free_at": 1900000000000}

def route_maker(seed_doc="default"):
    async def route_fn(route):
        u = route.request.url
        if "firebasejs" in u:
            body = STUB5
            if seed_doc == "default":
                body += ("\nwindow.__fakeDb.docs['uid-a'] = " + json.dumps(SEED) + ";\n").encode()
            await route.fulfill(status=200, content_type="application/javascript", body=body); return
        m = re.search(r"chunk-(\d+-\d+)\.json", u)
        if m and m.group(1) in CH: await route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=CH[m.group(1)]); return
        if "japji_sahib.json" in u: await route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=JAPJI); return
        if re.search(r"ang\d+\.v2\.json", u): await route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=V2); return
        if u.endswith(".mp3"): await route.fulfill(status=200, headers={"Accept-Ranges": "bytes"}, content_type="audio/mpeg", body=SILENT); return
        if u.startswith("https://fonts.g"): await route.abort(); return
        await route.continue_()
    return route_fn

async def page(pw, seed_doc="default"):
    b = await browser(pw)
    ctx = await b.new_context(viewport={"width": 412, "height": 880})
    pg = await ctx.new_page()
    await ctx.route("**/*", route_maker(seed_doc))
    await pg.goto(URL)
    await pg.wait_for_timeout(2500)
    return b, pg

async def start_playing(pg):
    await pg.evaluate("() => openAng(1)")
    await pg.wait_for_timeout(600)
    await pg.click("#playBtn")
    for _ in range(40):
        if await pg.evaluate("() => MC.mode") == "playing": return True
        await pg.wait_for_timeout(300)
    return False

async def my_entry(pg):
    return await pg.evaluate("() => { const cid = Store.cid(); return (window.__fakeDb.presColl['uid-a'] || {})[cid] || null; }")

async def main():
    async with async_playwright() as pw:
        # P1 — playing publishes my entry in the design's shape
        b, pg = await page(pw)
        ok = await start_playing(pg)
        await pg.wait_for_timeout(600)
        e = await my_entry(pg)
        keys = set(e.keys()) if e else set()
        check("P1: playback starts and my presence entry exists", ok and e is not None, e)
        check("P1: entry shape = the design's fields (playing/section/playAt/exp, exp = at + 24h)",
              e and e.get("playing") is True and e.get("section") == "free" and e.get("playAt", 0) > 0
              and e.get("exp", 0) - e.get("at", 0) == 86400000 and keys <= {"playing", "section", "item", "idx", "name", "at", "playAt", "build", "exp", "pos", "stop"}, keys)
        await b.close()

        # P2 — a stop addressed to me pauses me, names the taker, and is acked by omission
        b, pg = await page(pw)
        await start_playing(pg)
        await pg.evaluate("""() => {
          const cid = Store.cid();
          const cur = window.__fakeDb.presColl['uid-a'][cid];
          const e2 = Object.assign({}, cur, { stop: { by: "c-taker", name: "Pixel 8", at: Store.serverNow() } });
          window.__presSet('uid-a', cid, e2);
        }""")
        await pg.wait_for_timeout(900)
        mode = await pg.evaluate("() => MC.mode")
        float_on = await pg.evaluate("() => document.getElementById('stopFloat').classList.contains('on')")
        float_txt = await pg.evaluate("() => document.getElementById('stopFloat').textContent")
        e = await my_entry(pg)
        check("P2: the stop paused playback and the float names the taker", mode == "paused" and float_on and "Pixel 8" in float_txt, (mode, float_txt))
        check("P2: my next entry omits the consumed stop (the acknowledgement)", e is not None and "stop" not in e, e)
        await b.close()

        # P3 — rule 4: play on a live-held section opens the choice; 'Play from here' stops the holder and plays
        b, pg = await page(pw)
        await pg.evaluate("() => openAng(1)"); await pg.wait_for_timeout(600)
        await pg.evaluate("""() => {
          const now = Store.serverNow();
          window.__presSet('uid-a', 'c-holder', { playing: true, section: "free", item: 1, idx: 7, name: "Pixel 8", at: now, playAt: now - 5000, build: "v5.5", exp: now + 86400000 });
        }""")
        await pg.wait_for_timeout(500)
        await pg.click("#playBtn"); await pg.wait_for_timeout(700)
        dlg = await pg.evaluate("() => document.getElementById('leaseDialog').classList.contains('open')")
        mode = await pg.evaluate("() => MC.mode")
        check("P3: the press opened the choice instead of playing over the holder", dlg and mode != "playing", (dlg, mode))
        await pg.click("#leaseFromHere")
        for _ in range(40):
            if await pg.evaluate("() => MC.mode") == "playing": break
            await pg.wait_for_timeout(300)
        holder = await pg.evaluate("() => window.__fakeDb.presColl['uid-a']['c-holder']")
        mode = await pg.evaluate("() => MC.mode")
        check("P3: 'Play from here' wrote the stop to the holder and playback is mine", holder and holder.get("stop", {}).get("by") and mode == "playing", (holder, mode))
        await b.close()

        # P4 — rule 6: a fresher foreign player for my section stops me, deterministically
        b, pg = await page(pw)
        await start_playing(pg)
        await pg.evaluate("""() => {
          const now = Store.serverNow();
          window.__presSet('uid-a', 'c-winner', { playing: true, section: "free", item: 1, idx: 3, name: "Desktop", at: now, playAt: now + 60000, build: "v5.5", exp: now + 86400000 });
        }""")
        await pg.wait_for_timeout(900)
        mode = await pg.evaluate("() => MC.mode")
        float_txt = await pg.evaluate("() => document.getElementById('stopFloat').textContent")
        check("P4: the older player yielded; the float names the winner", mode == "paused" and "Desktop" in float_txt, (mode, float_txt))
        await b.close()

        # P5 — F9: a legacy single-doc presence entry still shows as a screen
        b, pg = await page(pw)
        await pg.evaluate("""() => {
          const now = Store.serverNow();
          return Sync.db.collection('presence').doc('uid-a').set({ "c-old": { playing: true, section: "free", item: 5, idx: 2, name: "Old Build", at: now, playAt: now, build: "v4", exp: now + 86400000 } }).then(() => window.__presNotify('uid-a'));
        }""")
        await pg.wait_for_timeout(900)
        line = await pg.evaluate("() => document.getElementById('screensLine').textContent")
        check("P5: the legacy entry is read during the transition (screens view)", "Old Build" in line, line)
        await b.close()

        # P6 — uncalibrated (never settled) writes no presence at all
        b, pg = await page(pw, seed_doc=None)
        await pg.evaluate("() => { window.__fakeDb.hangNextSets = 99; openAng(1); }"); await pg.wait_for_timeout(600)
        await pg.click("#playBtn"); await pg.wait_for_timeout(1500)
        calls = await pg.evaluate("() => window.__fakeDb.presSetCalls")
        check("P6: no settle -> no presence writes", calls == 0, calls)
        await b.close()

    print("FAILURES:", fails if fails else "none")
    print("ALL PASS" if not fails else f"{len(fails)} FAILURES")

asyncio.run(main())
