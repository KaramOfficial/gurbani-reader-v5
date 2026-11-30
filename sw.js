/* Gurbani Reader service worker (design §4.1 + §10.1/§10.2).
   The BUILD token below is one of three copies of one value (the HTML
   comment, the page's BUILD, and this one) — the phase gate asserts
   they are byte-identical before any ship. */
var BUILD = "v5.5.1";
var SHELL_CACHE = "reader-shell-" + BUILD;
var DATA_CACHE = "reader-data-v1";
var AUDIO_CACHE = "reader-audio-v1";
var SHELL = ["./", "index.html", "search-matcher.js", "search-transliterate.js"];
var AUDIO_MAX = 80;

self.addEventListener("install", function(ev){
  ev.waitUntil(
    caches.open(SHELL_CACHE).then(function(c){ return c.addAll(SHELL); })
      .catch(function(err){
        /* a partial shell never activates (§10.2) */
        return caches.delete(SHELL_CACHE).then(function(){
          return self.clients.matchAll().then(function(cs){
            cs.forEach(function(cl){ cl.postMessage({ type: "sw-install-fail" }); });
            throw err;
          });
        });
      })
  );
});

self.addEventListener("activate", function(ev){
  ev.waitUntil(
    caches.keys().then(function(keys){
      return Promise.all(keys.map(function(k){
        if(k.indexOf("reader-shell-") === 0 && k !== SHELL_CACHE) return caches.delete(k);
      }));
    }).then(function(){ return self.clients.claim(); })
  );
});

self.addEventListener("message", function(ev){
  if(ev.data && ev.data.type === "skipWaiting") self.skipWaiting();
});

function isAudio(url){
  return /\.mp3($|\?)/.test(url) && (url.indexOf("gurbani-audio-") !== -1 || url.indexOf("gurbani-checker") !== -1);
}
function isData(url){
  return url.indexOf("gurbani-checker/") !== -1 || url.indexOf("gurbani-voice-search/") !== -1;
}

self.addEventListener("fetch", function(ev){
  var req = ev.request;
  if(req.method !== "GET") return;
  var url = req.url;

  /* audio: cache-first, capped (§10.2: 80 entries) */
  if(isAudio(url)){
    ev.respondWith(
      caches.open(AUDIO_CACHE).then(function(c){
        return c.match(req).then(function(hit){
          if(hit) return hit;
          return fetch(req).then(function(res){
            if(res && (res.status === 200 || res.type === "opaque")){
              var copy = res.clone();
              c.put(req, copy).then(function(){ trimCache(AUDIO_CACHE, AUDIO_MAX); });
            }
            return res;
          });
        });
      })
    );
    return;
  }

  /* data (text, timings, search index): stale-while-revalidate */
  if(isData(url)){
    ev.respondWith(
      caches.open(DATA_CACHE).then(function(c){
        return c.match(req).then(function(hit){
          var net = fetch(req).then(function(res){
            if(res && res.status === 200) c.put(req, res.clone());
            return res;
          }).catch(function(){ return hit; });
          return hit || net;
        });
      })
    );
    return;
  }

  /* the shell (same-origin): network-first, cache falls back (§4.1) */
  if(url.indexOf(self.location.origin) === 0){
    ev.respondWith(
      fetch(req).then(function(res){
        if(res && res.status === 200){
          var copy = res.clone();
          caches.open(SHELL_CACHE).then(function(c){ c.put(req, copy); });
        }
        return res;
      }).catch(function(){
        return caches.match(req, { ignoreSearch: true });
      })
    );
  }
});

function trimCache(name, max){
  return caches.open(name).then(function(c){
    return c.keys().then(function(keys){
      if(keys.length <= max) return;
      return c.delete(keys[0]).then(function(){ return trimCache(name, max); });
    });
  });
}
