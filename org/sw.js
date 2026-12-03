// Minimaler Service Worker. Alle Pfade relativ zum Scope (läuft unter /dashboards/org/).
const CACHE = "vitalos-org-v1";

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

async function networkFirst(req) {
  const cache = await caches.open(CACHE);
  try {
    const res = await fetch(req);
    if (res.ok) cache.put(req, res.clone());
    return res;
  } catch (err) {
    const hit = await cache.match(req);
    if (hit) return hit;
    throw err;
  }
}

async function cacheFirst(req) {
  const cache = await caches.open(CACHE);
  const hit = await cache.match(req);
  if (hit) return hit;
  const res = await fetch(req);
  if (res.ok) cache.put(req, res.clone());
  return res;
}

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return; // coach-api, GAS, Fonts: nie anfassen
  if (req.mode === "navigate" || url.pathname.endsWith(".html") || url.pathname.endsWith("snapshot.json")) {
    e.respondWith(networkFirst(req));
  } else if (url.pathname.includes("/assets/") || /\.(png|svg|webmanifest)$/.test(url.pathname)) {
    e.respondWith(cacheFirst(req));
  }
});
