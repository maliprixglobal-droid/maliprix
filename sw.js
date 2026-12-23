/* Mali Prix Global, version web : garde l'appli sur le téléphone pour l'ouvrir vite, même sans réseau.
   Page, scripts et catalogue : on prend toujours la dernière version sur internet, sinon la copie gardée.
   Images et polices du catalogue intégré : la copie gardée d'abord (elles ne changent pas). */
const V = "mpg-web-c2bbb3bc94c6";
const CORE = ["./", "index.html", "mpg-web.js", "web.css", "manifest.webmanifest", "fonts/fonts.css", "logo.webp",
  "b1.webp", "b2.webp", "b3.webp", "b4.webp", "apple-touch-icon.png", "donnees/catalogue.json"];
self.addEventListener("install", e => {
  e.waitUntil(caches.open(V).then(c => Promise.all(CORE.map(u => c.add(u).catch(() => {})))).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.indexOf("mpg-web-") === 0 && k !== V).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
const fresh = /\.(html|js|css|json|webmanifest)$|\/$/;
self.addEventListener("fetch", e => {
  const r = e.request;
  if (r.method !== "GET") return;
  const u = new URL(r.url);
  if (u.origin !== location.origin) return;
  const key = u.origin + u.pathname;
  if (r.mode === "navigate" || fresh.test(u.pathname)) {
    e.respondWith(fetch(r, {cache: "no-store"}).then(res => {
      if (res.ok) { const cp = res.clone(); caches.open(V).then(c => c.put(key, cp)); }
      return res;
    }).catch(() => caches.match(key).then(m => m || caches.match(r.mode === "navigate" ? u.origin + u.pathname.replace(/[^\/]*$/, "") : key))
      .then(m => m || Response.error())));
    return;
  }
  e.respondWith(caches.match(key).then(m => m || fetch(r).then(res => {
    if (res.ok) { const cp = res.clone(); caches.open(V).then(c => c.put(key, cp)); }
    return res;
  })));
});
