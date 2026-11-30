import asyncio, json, re, sys
import os as _os
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from test_modes import browser, URL, CH, JAPJI, V2, SILENT, check, fails
from playwright.async_api import async_playwright

# V5.7 gate: library depth (design §5.3 step 6, §1.2 row 96/97) —
# erase that truly erases, the cloud record + the cloud cut, per-dataset
# erase, and the undelete archive. Every erase is proven by reading the
# store back, never by the write's success.
STUB6 = b"""
if(!window.firebase){
  window.__fakeDb = { docs: {}, listeners: {}, presDocs: {}, presDocListeners: {}, presColl: {}, presListeners: {}, presCollListeners: {}, setCalls: 0, presSetCalls: 0, hangNextSets: 0, failSignOut: false, failNextSets: 0, failCode: null };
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
SEED = {"sec_free": rec("ang", 165, 0, 1800000000000), "sec_free_at": 1907769600000}

async def route_fn(route):
    u = route.request.url
    if "firebasejs" in u:
        body = STUB6 + ("\nwindow.__fakeClock = 1907769500000;\nwindow.__fakeDb.docs['uid-a'] = " + json.dumps(SEED) + ";\n").encode()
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
    return b, ctx, pg

async def main():
    async with async_playwright() as pw:
        # E1 — erase this device: datasets gone, signed out, no repopulation on reboot
        b, ctx, pg = await page(pw)
        await pg.evaluate("""() => {
          localStorage.setItem('gr5park/uid-z', JSON.stringify({ sections: JSON.stringify({ free: 1 }) }));
          openAng(165);
        }""")
        await pg.wait_for_timeout(800)
        head_before = await pg.evaluate("() => (JSON.parse(localStorage.getItem('gr5ds/guest/sections') || '{}').free || {}).item")
        await pg.click("#libraryBtn"); await pg.wait_for_timeout(400)
        await pg.click("#eraseDeviceBtn")
        await pg.wait_for_timeout(500)
        signed_out = await pg.evaluate("() => !Sync.user")
        park_gone = await pg.evaluate("() => localStorage.getItem('gr5park/uid-z') === null")
        head_after = await pg.evaluate("() => { const s = JSON.parse(localStorage.getItem('gr5ds/guest/sections') || '{}'); return s.free ? s.free.item : null; }")
        check("E1: erase removed the parked dataset and signed out", park_gone and signed_out, (park_gone, signed_out))
        check("E1: read back after erase, the Ang 165 place is gone from the device", head_before == 165 and head_after != 165, (head_before, head_after))
        await b.close()

        # E2 — the cloud cut: delete the record; neither channel republishes; new activity resumes by use
        b, ctx, pg = await page(pw)
        await pg.evaluate("() => { window.__presSet('uid-a', 'c-otherdev', { playing: false, section: 'free', item: 3, idx: 0, name: 'Other', at: Store.serverNow(), playAt: 0, build: 'v5.5', exp: Store.serverNow() + 86400000 }); }")
        await pg.click("#libraryBtn"); await pg.wait_for_timeout(400)
        await pg.click("#deleteCloudBtn"); await pg.wait_for_timeout(1200)
        gone = await pg.evaluate("() => !window.__fakeDb.docs['uid-a'] && !(window.__fakeDb.presColl['uid-a'] && Object.keys(window.__fakeDb.presColl['uid-a']).length)")
        cut = await pg.evaluate("() => !!Store.meta().cloudCutAt")
        await pg.evaluate("() => { presWrite(); syncPushSoon('flush'); }")
        await pg.wait_for_timeout(1500)
        still_gone = await pg.evaluate("() => !window.__fakeDb.docs['uid-a'] && !(window.__fakeDb.presColl['uid-a'] && Object.keys(window.__fakeDb.presColl['uid-a']).length)")
        check("E2: cloud record + presence docs deleted, cut planted", gone and cut, (gone, cut))
        check("E2: under the cut, heartbeat and push republish nothing", still_gone)
        await pg.evaluate("() => openAng(9)"); await pg.wait_for_timeout(1600)
        resumed = await pg.evaluate("() => { const d = window.__fakeDb.docs['uid-a']; return !!d && JSON.parse(d.sec_free).item === 9; }")
        check("E2: genuine new activity clears the cut and sync resumes", resumed)
        await b.close()

        # E3 — per-dataset erase leaves the live dataset untouched
        b, ctx, pg = await page(pw)
        await pg.evaluate("""() => {
          localStorage.setItem('gr5park/uid-z', JSON.stringify({ sections: '{}' }));
          window.__authCb({ uid: 'uid-a', email: 'a@example.com' });
        }""")
        await pg.wait_for_timeout(1200)
        await pg.click("#libraryBtn"); await pg.wait_for_timeout(500)
        rows = await pg.evaluate("() => document.querySelectorAll('#parkedList .menu-row').length")
        await pg.evaluate("""() => {
          const rows = document.querySelectorAll('#parkedList .menu-row');
          for(const r of rows){ if(r.textContent.includes('uid-z')){ r.querySelector('button').click(); return; } }
        }""")
        await pg.wait_for_timeout(600)
        gone = await pg.evaluate("() => localStorage.getItem('gr5park/uid-z') === null")
        live = await pg.evaluate("() => { const s = JSON.parse(localStorage.getItem('gr5ds/guest/sections') || '{}'); return s.free ? s.free.item : null; }")
        check("E3: the parked dataset was listed and erased alone", rows >= 1 and gone and live == 165, (rows, gone, live))
        await b.close()

        # E4 — undelete: a remote tombstone archives; Undo re-creates under a new id; the tombstone stands
        b, ctx, pg = await page(pw)
        await pg.evaluate("""() => {
          const now = Date.now();
          Store.setCatalogue({ list: [{ id: "p1", name: "Morning Paath" }], current: null, deleted: {}, undoArchive: null, actTs: 1000, dev: Store.cid() });
          Store.headSet('paath:p1', { mode: 'paath', item: 'p1', idx: 42, start: null }, 'jump');
          const d = window.__fakeDb.docs['uid-a'];
          d.rec_paaths = JSON.stringify({ list: [], current: null, deleted: { p1: { v: 3, deletedAt: now, actTs: now, dev: 'c-other' } }, actTs: now + 100000, dev: 'c-other' });
          window.__fakeNotify('uid-a');
        }""")
        await pg.wait_for_timeout(1200)
        arch = await pg.evaluate("() => Store.catalogue().undoArchive")
        await pg.click("#libraryBtn"); await pg.wait_for_timeout(400)
        row_vis = await pg.evaluate("() => document.getElementById('undoDeleteRow').style.display !== 'none'")
        check("E4: the remote delete archived {entry, head} on this device", bool(arch and arch.get("name") == "Morning Paath" and arch.get("head") and arch["head"].get("idx") == 42) and row_vis, arch)
        await pg.click("#undoDeleteBtn"); await pg.wait_for_timeout(800)
        after = await pg.evaluate("""() => {
          const c = Store.catalogue();
          const nid = (c.list[0] || {}).id;
          const h = nid ? Store.get('paath:' + nid) : null;
          return { list: c.list, tomb: !!c.deleted.p1, arch: c.undoArchive, headIdx: h ? h.idx : null };
        }""")
        check("E4: Undo re-created under a NEW id at the archived line; tombstone stands; archive spent",
              len(after["list"]) == 1 and after["list"][0]["id"] != "p1" and after["list"][0]["name"] == "Morning Paath"
              and after["tomb"] and after["arch"] is None and after["headIdx"] == 42, after)
        await b.close()

        # E5 — erase with unconfirmable sign-out refuses completion, and says so
        b, ctx, pg = await page(pw)
        await pg.evaluate("() => { window.__fakeDb.failSignOut = true; }")
        await pg.click("#libraryBtn"); await pg.wait_for_timeout(400)
        await pg.click("#eraseDeviceBtn"); await pg.wait_for_timeout(2400)
        toast_txt = await pg.evaluate("() => document.getElementById('toast').textContent")
        still_in = await pg.evaluate("() => !!Sync.user")
        check("E5: unconfirmable sign-out -> completion refused and stated, still signed in", "incomplete" in toast_txt and still_in, toast_txt)
        await b.close()

    print("FAILURES:", fails if fails else "none")
    print("ALL PASS" if not fails else f"{len(fails)} FAILURES")

asyncio.run(main())
