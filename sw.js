// Offline cache. The page and the encrypted data are fetched network-first, so a new build reaches devices on the next visit;
// fonts and icons are cache-first and stored the first time they are used.
const CACHE = "remedies-v4";
const SHELL = ["./", "index.html", "sky.js", "manifest.webmanifest", "icon.svg", "icon-192.png", "icon-512.png",
  "fonts/montserrat-latin-400-normal.woff2", "fonts/montserrat-latin-ext-400-normal.woff2",
  "fonts/montserrat-latin-300-normal.woff2", "fonts/montserrat-latin-600-normal.woff2"];
self.addEventListener("install", e => e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())));
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin) return;
  const fresh = u.pathname.endsWith("data.enc.json") || u.pathname.endsWith("sky.js") || u.pathname.endsWith("/") || u.pathname.endsWith("index.html");
  const store = r => { if (r.ok) { const c = r.clone(); caches.open(CACHE).then(k => k.put(e.request, c)); } return r; };
  if (fresh) e.respondWith(fetch(e.request).then(store).catch(() => caches.match(e.request, { ignoreSearch: true })));
  else e.respondWith(caches.match(e.request).then(m => m || fetch(e.request).then(store)));
});
