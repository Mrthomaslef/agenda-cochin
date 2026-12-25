const CACHE_NAME = "cochin-ri-pwa-v234";
const ASSETS = [
  "./",
  "./index.html",
  "./manifest.json?v=3",
  "./icon.svg?v=3",
  "./apple-touch-icon.png?v=3",
  "./icon-192.png?v=3",
  "./icon-512.png?v=3"
];

self.addEventListener("install", event => {
  self.skipWaiting();
  event.waitUntil(
    caches.open(CACHE_NAME).then(async cache => {
      for (const url of ASSETS) {
        try {
          const res = await fetch(url, { cache: "no-store" });
          if (res.ok) await cache.put(url, res);
        } catch (_) {}
      }
    })
  );
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== CACHE_NAME).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
      .then(() => self.clients.matchAll({ type: "window" }))
      .then(clients => {
        for (const client of clients) {
          if ("navigate" in client) {
            client.navigate(client.url).catch(() => {});
          }
        }
      })
  );
});

self.addEventListener("fetch", event => {
  const req = event.request;
  if (req.method !== "GET" || req.url.includes("supabase.co") || req.url.includes("script.google.com") || req.url.includes("googleusercontent.com")) {
    return;
  }
  event.respondWith(
    fetch(req, { cache: "no-store" })
      .then(res => {
        // Ne garder en mémoire que les réponses valides (jamais une page d'erreur pendant une coupure)
        if (res.ok) {
          const copies = [res.clone(), res.clone(), res.clone()];
          caches.open(CACHE_NAME).then(c => {
            c.put(req, copies[0]);
            if (req.url.includes("index.html")) {
              c.put("./index.html", copies[1]);
              c.put("./", copies[2]);
            }
          }).catch(() => {});
        }
        return res;
      })
      .catch(() => caches.match(req))
  );
});
