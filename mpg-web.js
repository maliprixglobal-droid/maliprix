/* Mali Prix Global, version web (iPhone et navigateur).
   Ce fichier joue le rôle de l'appli Android (MainActivity.Bridge) pour la même page index.html :
   l'affiche, les fiches et le stock viennent de donnees/catalogue.json, préparé toutes les 15 minutes
   par GitHub (outils/catalogue.py). Le reste de la page est exactement celle de l'appli Android. */
(function () {
  "use strict";
  var KEY = "mpg_web_cat", SEEN = "mpg_web_vu", HINT = "mpg_web_astuce";
  var DATA = "donnees/catalogue.json";
  var NAVY = "#0c1a3a", DARK = "#0a0e18";
  function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  var raw = lsGet(KEY) || "{}", cat;
  try { cat = JSON.parse(raw) || {}; } catch (e) { cat = {}; }
  var BASE = location.origin + location.pathname.replace(/[^\/]*$/, "");
  var isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  var standalone = !!(navigator.standalone || (window.matchMedia && matchMedia("(display-mode: standalone)").matches));
  document.documentElement.setAttribute("data-web", standalone ? "app" : "safari");

  window.MPG = {
    setBars: function (dark) {
      var c = dark ? DARK : NAVY, m = document.querySelector('meta[name="theme-color"]');
      if (m) m.setAttribute("content", c);
      document.documentElement.style.setProperty("--sbar", c);
    },
    posters: function () { return JSON.stringify(Array.isArray(cat.affiches) ? cat.affiches : []); },
    fiches: function () { return JSON.stringify(Array.isArray(cat.fiches) ? cat.fiches : []); },
    /* 2.7 : albums photos et descriptions (sous-dossiers du dossier des affiches). */
    albums: function () { return JSON.stringify(Array.isArray(cat.albums) ? cat.albums : []); },
    stock: function () { return JSON.stringify(cat.stock && typeof cat.stock === "object" ? cat.stock : {rupture: [], reste: {}}); },
    stockOn: function () { return false; },
    owner: function () { return false; },
    share: function (t) {
      try { if (navigator.share) { navigator.share({text: String(t)}).catch(function () {}); return; } } catch (e) {}
      location.href = "https://wa.me/?text=" + encodeURIComponent(String(t));
    },
    version: function () { return "3.0"; },
    /* Lien « Partager l'application » : l'adresse du site une fois publié, sinon la page de téléchargement Android. */
    page: function () { return /(^|\.)github\.io$|^localhost$/.test(location.hostname) ? BASE : "https://claude.ai/artifact/QBN9t8yKMequrWUXYnjkpW"; },
    refresh: function () { load(); }
  };

  /* ---------- Lecture du catalogue ---------- */
  var busy = false, last = 0;
  function valid(o) { return o && typeof o === "object" && Array.isArray(o.affiches) && Array.isArray(o.fiches); }
  function load() {
    if (busy) return;
    busy = true; last = Date.now();
    fetch(DATA + "?t=" + Date.now(), {cache: "no-store"}).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.text();
    }).then(function (txt) {
      var o = JSON.parse(txt);
      if (!valid(o)) return;
      var changed = JSON.stringify([o.affiches, o.fiches, o.stock, o.albums]) !== JSON.stringify([cat.affiches, cat.fiches, cat.stock, cat.albums]);
      cat = o; lsSet(KEY, txt);
      if (changed && window.onPosters) { try { window.onPosters(); } catch (e) {} }
      news();
    }).catch(function () { last = 0; }).then(function () { busy = false; });
  }

  /* ---------- Message « nouveautés » à l'ouverture ---------- */
  function news() {
    var list = Array.isArray(cat.affiches) ? cat.affiches : [], prev = +(lsGet(SEEN) || 0), now = Date.now();
    var newest = list.reduce(function (m, p) { return p && p.t > m ? p.t : m; }, 0);
    if (!prev) { lsSet(SEEN, String(Math.max(now, newest))); return; } // première visite : rien à annoncer
    var n = list.filter(function (p) { return p && p.t > 1 && p.t > prev; }).length;
    if (!n) return;
    lsSet(SEEN, String(Math.max(now, newest)));
    showNews(n);
  }
  function showNews(n) {
    if (document.getElementById("mpgnews") || location.hash === "#bienvenue") return;
    var d = document.createElement("div");
    d.id = "mpgnews"; d.className = "mpgnews";
    d.setAttribute("role", "dialog"); d.setAttribute("aria-modal", "true");
    var t = n === 1 ? "1 nouvel article" : n + " nouveaux articles";
    d.innerHTML = '<div class="mpgnews-box"><div class="mpgnews-ic"><svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L3 13V3h10l7.6 7.6a2 2 0 0 1 0 2.8z"/><circle cx="7.5" cy="7.5" r="1.5"/></svg></div>'
      + "<h2></h2><p>Nouveautés dans l'appli depuis votre dernière visite.</p>"
      + '<button type="button" class="mpgnews-go">Voir les nouveautés</button><button type="button" class="mpgnews-x">Plus tard</button></div>';
    d.querySelector("h2").textContent = t;
    function close() { if (d.parentNode) d.parentNode.removeChild(d); }
    d.addEventListener("click", function (e) {
      if (e.target.closest(".mpgnews-go")) { close(); location.hash = "#nouveautes"; return; }
      if (e.target.closest(".mpgnews-x") || e.target === d) close();
    });
    document.body.appendChild(d);
  }

  /* ---------- Astuce : installer sur l'écran d'accueil (iPhone dans Safari) ---------- */
  function hint() {
    if (!isIOS || standalone || location.hash) return;
    if (Date.now() - (+(lsGet(HINT) || 0)) < 14 * 864e5) return;
    if (document.getElementById("mpghint")) return;
    var d = document.createElement("div");
    d.id = "mpghint"; d.className = "mpghint";
    d.innerHTML = '<img src="apple-touch-icon.png" alt=""><div><b>Installer Mali Prix sur votre iPhone</b>'
      + '<span>Touchez <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-label="Partager"><path d="M12 3v12M7 8l5-5 5 5"/><path d="M5 12v7a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-7"/></svg> en bas de Safari, puis « Sur l\'écran d\'accueil ».</span></div>'
      + '<button type="button" aria-label="Fermer">×</button>';
    d.querySelector("button").addEventListener("click", function () { lsSet(HINT, String(Date.now())); d.parentNode.removeChild(d); });
    document.body.appendChild(d);
  }
  window.addEventListener("hashchange", function () { var h = document.getElementById("mpghint"); if (h && location.hash) h.parentNode.removeChild(h); });

  /* ---------- Démarrage ---------- */
  function start() {
    load();
    setTimeout(hint, 1500);
    setInterval(function () { if (!document.hidden && Date.now() - last > 5 * 60000) load(); }, 60000);
  }
  document.addEventListener("visibilitychange", function () { if (!document.hidden && Date.now() - last > 30000) load(); });
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
  if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost")) {
    try { navigator.serviceWorker.register("sw.js").catch(function () {}); } catch (e) {}
  }
})();
