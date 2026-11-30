#!/usr/bin/env python3
"""V5.4 gate — offline + build identity (design §4.1/§4.2, §10.1/§10.2).

  T1  the three BUILD token copies agree (HTML comment, page JS, sw.js)
  T2  the service worker registers and controls the page
  T3  cold start OFFLINE renders the head's Ang from cache (row 28's core)
  T4  update: a newer build waits -> the update bar shows -> tap ->
      reload on the new build, and the reader's place survives (N -> N+1)

Async API, like test_modes (its route_fn is a coroutine).
"""
import asyncio, functools, http.server, json, os, re, shutil, sys, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_modes as tm
from playwright.async_api import async_playwright

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "/tmp/swsite-v54"
fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name, extra)
    if not cond: fails.append(name)

def token(text):
    m = re.search(r"reader-build:([a-z0-9.\-]+)", text) or re.search(r'BUILD\s*=\s*"([a-z0-9.\-]+)"', text)
    return m.group(1) if m else None

async def main():
    html = open(os.path.join(REPO, "index.html")).read()
    swjs = open(os.path.join(REPO, "sw.js")).read()
    t_comment = token(html)
    t_js = re.search(r'var BUILD = "([a-z0-9.\-]+)"', html).group(1)
    t_sw = re.search(r'var BUILD = "([a-z0-9.\-]+)"', swjs).group(1)
    check("tokens: three copies, one value", t_comment == t_js == t_sw, f"{t_comment}/{t_js}/{t_sw}")
    BUILD = t_js

    if os.path.exists(SITE): shutil.rmtree(SITE)
    os.makedirs(SITE)
    for f in ("index.html", "sw.js", "search-matcher.js", "search-transliterate.js"):
        shutil.copy(os.path.join(REPO, f), os.path.join(SITE, f))
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=SITE)
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    ORIGIN = f"http://127.0.0.1:{port}"
    URL = ORIGIN + "/index.html"
    print("serving", URL)

    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844})
        page = await ctx.new_page()
        async def h(route):
            if route.request.url.startswith(ORIGIN):
                await route.continue_()
            else:
                await tm.route_fn(route)
        await ctx.route("**/*", h)   # context-level: also intercepts the SW's own fetches

        await page.goto(URL)
        await page.wait_for_selector("section .line", timeout=20000)
        n = await page.evaluate("document.querySelectorAll('section .line').length")
        check("online: Ang 1 renders", n == 23, str(n))

        await page.reload(); await page.wait_for_selector("section .line", timeout=20000)
        await page.wait_for_function("!!(navigator.serviceWorker && navigator.serviceWorker.controller)", timeout=15000)
        check("sw: worker controls the page", True)
        has_data = await page.evaluate("""async () => {
            const c = await caches.open('reader-data-v1');
            const keys = await c.keys();
            return keys.some(k => k.url.includes('chunk-1-100'));
        }""")
        check("sw: Ang data cached (SWR filled reader-data)", bool(has_data))

        await ctx.set_offline(True)
        await page.reload()
        await page.wait_for_selector("section .line", timeout=20000)
        n2 = await page.evaluate("document.querySelectorAll('section .line').length")
        check("offline: cold start renders Ang 1 from cache", n2 == 23, str(n2))
        await ctx.set_offline(False)

        # the reader's place is established through the app's own door
        # (the store) — writing the gr5-head projection key directly is
        # the abolished side door (§1.4) and proves nothing
        await page.evaluate("() => goTo('ang', 7, 3)"); await page.wait_for_timeout(600)
        for f in ("index.html", "sw.js"):
            pth = os.path.join(SITE, f)
            s = open(pth).read().replace(BUILD, BUILD + "b")
            open(pth, "w").write(s)
        await page.evaluate("navigator.serviceWorker.getRegistration().then(r => r.update())")
        await page.wait_for_selector("#updateBar:not([hidden])", timeout=20000)
        check("update: the bar announces the waiting build", True)
        async with page.expect_navigation(timeout=20000):
            await page.click("#updateBar")
        await page.wait_for_selector("section .line", timeout=20000)
        new_build = await page.evaluate("window.BUILD")
        head = await page.evaluate("JSON.parse(localStorage.getItem('gr5-head'))")
        check("update: page now runs the new build", new_build == BUILD + "b", str(new_build))
        check("update: the reader's place survived N -> N+1", head == {"kind": "ang", "id": 7, "l": 3}, json.dumps(head))
        await b.close()
    httpd.shutdown()
    print("FAILURES:", fails if fails else "none")
    print("ALL PASS" if not fails else "SOME FAILED")
    sys.exit(1 if fails else 0)

asyncio.run(main())
