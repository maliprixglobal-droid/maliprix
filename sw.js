/* Mali Prix Global : garde l'appli et les photos vues pour l'ouvrir même sans réseau. */
const V = "mpg-web-1";
const SHELL = ["./", "index.html", "manifest.webmanifest", "logo.webp", "b1.webp", "b2.webp", "b3.webp", "b4.webp", "apple-touch-icon.png", "icon-192.png", "icon-512.png", "fonts/fonts.css", "fonts/Poppins-400-latin-ext.woff2", "fonts/Poppins-400-latin.woff2", "fonts/Poppins-500-latin-ext.woff2", "fonts/Poppins-500-latin.woff2", "fonts/Poppins-600-latin-ext.woff2", "fonts/Poppins-600-latin.woff2", "fonts/Poppins-700-latin-ext.woff2", "fonts/Poppins-700-latin.woff2", "fonts/Poppins-800-latin-ext.woff2", "fonts/Poppins-800-latin.woff2"];
self.addEventListener("install", e => { e.waitUntil(caches.open(V).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x !== V).map(x => caches.delete(x)))).then(() => self.clients.claim())); });
self.addEventListener("fetch", e => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== "GET" || u.origin !== location.origin) return;
  if (r.mode === "navigate") { /* la page : réseau d'abord, pour les mises à jour */
    e.respondWith(fetch(r).then(res => { const c = res.clone(); caches.open(V).then(x => x.put("index.html", c)); return res; }).catch(() => caches.match("index.html")));
    return; }
  e.respondWith(caches.match(r).then(hit => hit || fetch(r).then(res => { if (res.ok) { const c = res.clone(); caches.open(V).then(x => x.put(r, c)); } return res; })));
});
