import asyncio, json, re, sys
import os as _os
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from test_modes import browser, URL, CH, JAPJI, V2, SILENT, check, fails
from playwright.async_api import async_playwright

# V5.8 gate: the remaining surface (design §6, §10.4, §2.7 rules 2/7,
# rows 52/83/102) + the night focus falloff restored from the
# pre-redesign build. DAYBASE is midday on the corrected clock, so
# day/night in these checks is decided by the appearance, not the hour.
STUB7 = b"""
if(!window.firebase){
  window.__fakeDb = { docs: {}, listeners: {}, presDocs: {}, presDocListeners: {}, presColl: {}, presListeners: {}, presCollListeners: {}, setCalls: 0, presSetCalls: 0, hangNextSets: 0, failSignOut: false, failCode: null, failNextSets: 0, failCode: null };
  window.__fakeUser = { uid: "uid-a", email: "a@example.com" };
  window.__fakeClock = 1900000000000;
  function fakeSnapOf(uid){ var d = window.__fakeDb.docs[uid] || null; return { exists: !!d, metadata: { hasPendingWrites: false, fromCache: false }, data: function(){ return d || {}; } }; }
  function fakeNotify(uid){ var s = fakeSnapOf(uid); (window.__fakeDb.listeners[uid] || []).slice().forEach(function(cb){ cb(s); }); }
  window.__fakeSnap = fakeSnapOf; window.__fakeNotify = fakeNotify;
  function presDocSnap(uid, cid){ var d = (window.__fakeDb.presColl[uid] || {})[cid] || null; return { exists: !!d, id: cid, ref: { delete: function(){ if(window.__fakeDb.presColl[uid]) delete window.__fakeDb.presColl[uid][cid]; presNotifyColl(uid); return Promise.resolve(); } }, metadata: { hasPendingWrites: false, fromCache: false }, data: function(){ return d || {}; } }; }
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
        delete: function(){ if(window.__fakeDb.presColl[uid]) delete window.__fakeDb.presColl[uid][cid]; presNotifyColl(uid); return Promise.resolve(); },
        onSnapshot: function(cb){ setTimeout(function(){ cb(presDocSnap(uid, cid)); }, 0); return function(){}; }
      }; },
      get: function(){ return Promise.resolve(presCollSnap(uid)); },
      onSnapshot: function(cb){ (window.__fakeDb.presCollListeners[uid] = window.__fakeDb.presCollListeners[uid] || []).push(cb); setTimeout(function(){ cb(presCollSnap(uid)); }, 0); return function(){}; }
    };
  }
  var authFn = function(){ var self = { currentUser: window.__fakeUser,
    onAuthStateChanged: function(cb){ window.__authCb = cb; setTimeout(function(){ cb(window.__fakeUser); }, 0); },
    signInWithPopup: function(){ return Promise.resolve(); },
    signInWithRedirect: function(){ return Promise.resolve(); },
    signOut: function(){ if(window.__fakeDb.failSignOut) return Promise.reject(new Error("network")); self.currentUser = null; window.__authCb(null); return Promise.resolve(); }
  }; return self; };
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
        delete: function(){ delete window.__fakeDb.docs[uid]; fakeNotify(uid); return Promise.resolve(); },
        set: function(obj){ window.__fakeDb.setCalls++;
          if(window.__fakeDb.failNextSets > 0){ window.__fakeDb.failNextSets--; return Promise.reject({ code: window.__fakeDb.failCode || "unavailable" }); }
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

DAY = 1907769600000
def rec(mode, item, idx, actTs, reason="jump", dev="c-other", leaseAt=None):
    r = {"v": 3, "mode": mode, "item": item, "idx": idx, "start": None,
         "actTs": actTs, "rawTs": actTs, "dev": dev, "reason": reason, "intentTs": actTs, "soff": 4000}
    if leaseAt: r["leaseAt"] = leaseAt
    return json.dumps(r)
SEED = {"sec_free": rec("ang", 1, 0, DAY - 10000000), "sec_free_at": DAY}

async def route_fn(route):
    u = route.request.url
    if "firebasejs" in u:
        body = STUB7 + ("\nwindow.__fakeClock = " + str(DAY - 100000) + ";\nwindow.__fakeDb.docs['uid-a'] = " + json.dumps(SEED) + ";\n").encode()
        await route.fulfill(status=200, content_type="application/javascript", body=body); return
    m = re.search(r"chunk-(\d+-\d+)\.json", u)
    if m and m.group(1) in CH: await route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=CH[m.group(1)]); return
    if "japji_sahib.json" in u: await route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=JAPJI); return
    if re.search(r"ang\d+\.v2\.json", u): await route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=V2); return
    if u.endswith(".mp3"): await route.fulfill(status=200, headers={"Accept-Ranges": "bytes"}, content_type="audio/mpeg", body=SILENT); return
    if u.startswith("https://fonts.g"): await route.abort(); return
    await route.continue_()

async def page(pw):
    b = await browser(pw)
    ctx = await b.new_context(viewport={"width": 412, "height": 880})
    pg = await ctx.new_page()
    pg.on("dialog", lambda d: asyncio.get_event_loop().create_task(d.accept()))
    await ctx.route("**/*", route_fn)
    await pg.goto(URL)
    await pg.wait_for_timeout(2500)
    return b, pg

async def set_appr(pg, v):
    await pg.evaluate("""(v) => { Store.prefSet('appearance', v); state.appr = v; applyAppr(); }""", v)
    await pg.wait_for_timeout(300)

async def push_remote(pg, field, record, at):
    await pg.evaluate("""([f, r, at]) => {
      const d = window.__fakeDb.docs['uid-a'];
      d[f] = r; d[f.replace(/$/, '_at')] = at;
      window.__fakeNotify('uid-a');
    }""", [field, record, at])
    await pg.wait_for_timeout(900)

async def main():
    async with async_playwright() as pw:
        # N1 — falloff restored: night + full veils bracket the head section; off/day hide them
        b, pg = await page(pw)
        await set_appr(pg, "night")
        await pg.evaluate("() => { const s = document.querySelector('section[data-id=\"1\"]'); window.scrollTo(0, Math.max(0, s.offsetTop - 300)); }")
        await pg.wait_for_timeout(600)
        veils = await pg.evaluate("() => { const s = document.querySelector('section[data-id=\"1\"]'); const r = s.getBoundingClientRect(); return { top: document.getElementById('foTop').classList.contains('on'), bot: document.getElementById('foBot').classList.contains('on'), th: parseInt(document.getElementById('foTop').style.height || '0'), rectTop: Math.round(r.top) }; }")
        check("N1: veils show at night; the top veil ends exactly at the head section's top edge", veils["top"] and veils["bot"] and abs(veils["th"] - veils["rectTop"]) <= 2, veils)
        await pg.evaluate("() => { const s = document.querySelector('section[data-id=\"1\"]'); window.scrollTo(0, s.offsetTop + s.offsetHeight - window.innerHeight + 200); }")
        await pg.wait_for_timeout(600)
        veils = await pg.evaluate("() => { const s = document.querySelector('section[data-id=\"1\"]'); const r = s.getBoundingClientRect(); return { bot: document.getElementById('foBot').classList.contains('on'), bh: parseInt(document.getElementById('foBot').style.height || '0'), want: Math.round(window.innerHeight - r.bottom) }; }")
        check("N1: the bottom veil starts exactly at the head section's bottom edge", veils["bot"] and abs(veils["bh"] - veils["want"]) <= 2, veils)
        await pg.evaluate("() => { Store.prefSet('falloff', 'off'); paintNightFalloff(); }")
        veils2 = await pg.evaluate("() => ({ top: document.getElementById('foTop').classList.contains('on'), bot: document.getElementById('foBot').classList.contains('on') })")
        check("N1: falloff off hides both veils", not veils2["top"] and not veils2["bot"], veils2)
        await pg.evaluate("() => { Store.prefSet('falloff', 'full'); }")
        await set_appr(pg, "day")
        await pg.evaluate("() => paintNightFalloff()")
        veils3 = await pg.evaluate("() => document.getElementById('foBot').classList.contains('on')")
        check("N1: no veils in day appearance", not veils3)
        await b.close()

        # N2 — the coordinator: one visible, priority preempts, state() tells the truth
        b, pg = await page(pw)
        st = await pg.evaluate("""() => {
          FloatQ.request('toast', 1, 'first');
          const afterToast = window.__floatQ.state();
          FloatQ.request('head', 3, 'place moved');
          const afterHead = window.__floatQ.state();
          return { afterToast, afterHead, toastOn: document.getElementById('toast').classList.contains('on'), headOn: document.getElementById('headFloat').classList.contains('on') };
        }""")
        check("N2: a priority-3 float preempts a toast; the toast queues", st["afterToast"]["cur"] == "toast" and st["afterHead"]["cur"] == "head" and st["afterHead"]["queue"] == ["toast"] and not st["toastOn"] and st["headOn"], st)
        await b.close()

        # N3 — row 102: a discrete remote jump on screen -> one head float, view unmoved, Recenter lands it
        b, pg = await page(pw)
        await pg.evaluate("() => openAng(1)"); await pg.wait_for_timeout(700)
        y0 = await pg.evaluate("() => Math.round(window.scrollY)")
        await push_remote(pg, "sec_free", rec("ang", 1, 8, DAY + 5000), DAY + 5000)
        fl = await pg.evaluate("() => ({ on: document.getElementById('headFloat').classList.contains('on'), txt: document.getElementById('headFloatText').textContent, cur: window.__floatQ.state().cur, y: Math.round(window.scrollY) })")
        check("N3: one head float names the place; the view did not move", fl["on"] and "line 9" in fl["txt"] and fl["cur"] == "head" and abs(fl["y"] - y0) <= 5, fl)
        await pg.click("#headFloatBtn"); await pg.wait_for_timeout(900)
        landed = await pg.evaluate("() => { const l = document.querySelector('section[data-id=\"1\"] .line[data-l=\"8\"]'); return l ? Math.round(l.getBoundingClientRect().top) : null; }")
        tb = await pg.evaluate("() => document.getElementById('topbar').offsetHeight")
        check("N3: the float's Recenter lands on the new head line", landed is not None and abs(landed - (tb + 84)) < 90, (landed, tb))
        await b.close()

        # N4 — a follow stream under a live lease is silent (rule 2)
        b, pg = await page(pw)
        await pg.evaluate("() => openAng(1)"); await pg.wait_for_timeout(700)
        now = await pg.evaluate("() => Store.serverNow()")
        await push_remote(pg, "sec_free", rec("ang", 1, 5, DAY + 6000, reason="follow", leaseAt=now), DAY + 6000)
        st = await pg.evaluate("() => ({ cur: window.__floatQ.state().cur, head: JSON.parse(localStorage.getItem('gr5ds/guest/sections')).free.idx })")
        check("N4: the stream applied the head and requested nothing", st["cur"] is None and st["head"] == 5, st)
        await b.close()

        # N5 — a discrete change off screen -> one informational toast, no Recenter float
        b, pg = await page(pw)
        await pg.evaluate("() => openAng(1)"); await pg.wait_for_timeout(700)
        await push_remote(pg, "sec_bani_japji", rec("bani", "japji", 12, DAY + 7000), DAY + 7000)
        st = await pg.evaluate("() => ({ cur: window.__floatQ.state().cur, toast: document.getElementById('toast').textContent, headOn: document.getElementById('headFloat').classList.contains('on') })")
        check("N5: off-screen discrete change = one toast naming the place, no head float", st["cur"] == "toast" and "line 13" in st["toast"] and not st["headOn"], st)
        await b.close()

        # N6 — rows 52/83: night holds toasts to the badge; a first suspension still floats, dimmed, once
        b, pg = await page(pw)
        await set_appr(pg, "night")
        held = await pg.evaluate("() => { toast('quiet note'); return { st: window.__floatQ.state(), badge: document.getElementById('libBadge').style.display }; }")
        check("N6: at night a toast is held to the badge, not shown", held["st"]["held"] == 1 and held["badge"] == "block", held)
        await pg.evaluate("() => { window.__fakeDb.failCode = 'permission-denied'; window.__fakeDb.failNextSets = 1; openAng(7); }")
        await pg.wait_for_timeout(2500)
        sf = await pg.evaluate("() => ({ on: document.getElementById('stopFloat').classList.contains('on'), dim: document.getElementById('stopFloat').classList.contains('dim'), txt: document.getElementById('stopFloat').textContent, cur: window.__floatQ.state().cur })")
        check("N6: the first suspension floats that night — dimmed, safety text", sf["on"] and sf["dim"] and "Sync paused" in sf["txt"] and sf["cur"] == "safety", sf)
        await pg.evaluate("() => FloatQ.dismiss()")
        await pg.evaluate("() => { window.__fakeDb.failNextSets = 1; openAng(8); }")
        await pg.wait_for_timeout(2500)
        sf2 = await pg.evaluate("() => window.__floatQ.state()")
        check("N6: a repeat suspension the same episode stays a note (no second float)", sf2["cur"] != "safety", sf2)
        await b.close()

    print("FAILURES:", fails if fails else "none")
    print("ALL PASS" if not fails else f"{len(fails)} FAILURES")

asyncio.run(main())
