#!/usr/bin/env python3
"""Mali Prix Global, version web (iPhone) : prépare donnees/catalogue.json.

Lancé par GitHub toutes les 15 minutes (voir .github/workflows/catalogue.yml).
Il fait côté serveur ce que l'appli Android fait sur le téléphone (Posters.java,
Fiches.java, Stock.java), car un navigateur n'a pas le droit de lire les pages
de Google Drive directement :
  - liste les affiches du dossier public « Affiches Mali Prix », la plus récente d'abord ;
  - lit les fiches (fiche-<idAffiche>.json), le stock (stock-mali-prix.json) et le
    repère de version (version-N) du dossier public « Fiches Mali Prix » ;
  - 2.7 : lit les albums photos, c'est-à-dire les sous-dossiers du dossier des affiches :
    leurs images (photos du produit) et leur fichier texte ou Google Doc (description),
    comme Albums.java.
Rien que la bibliothèque standard de Python. Si Drive ne répond pas, l'ancien
catalogue est gardé tel quel.

Usage : python3 catalogue.py DOSSIER_DONNEES   (ex. docs/donnees)
"""
import json
import os
import re
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

AFFICHES = "1Gmy9eeJRZDT7FU_7bi9tbj-uDmZ_sJtZ"
FICHES = "1CiBIxllHkkCUBPLDiAM_VOOlTqz-9a-U"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

FILE = re.compile(r"/file/d/([A-Za-z0-9_-]{20,})")
LINK = re.compile(r"/(file/d|drive/folders|document/d)/([A-Za-z0-9_-]{20,})")
IMAGE = re.compile(r"(?i).*\.(jpe?g|png|webp|heic|heif|gif|bmp)$")
TEXT = re.compile(r"(?i).*\.(txt|text)$")
OTHER = re.compile(r"(?i).*\.(mp4|mov|avi|mkv|3gp|webm|pdf|docx?|xlsx?|pptx?|zip|apk|mp3|m4a|wav|json)$")
MAX_PHOTOS, MAX_TEXT = 15, 6000
TITLE = re.compile(r'flip-entry-title"[^>]*>([^<]*)<')
MOD = re.compile(r'flip-entry-last-modified"[^>]*>(?:\s*<[^>]+>)*\s*([^<]+?)\s*<')
SKIP = re.compile(r"(?i).*\.(mp4|mov|avi|mkv|3gp|webm|pdf|docx?|xlsx?|pptx?|txt|zip|apk|mp3|m4a|wav)$")
VERSION = re.compile(r'(?i)flip-entry-title"[^>]*>\s*version[-_ ]?(\d{1,6})(?!\d)')
MARKER = re.compile(r"(?i)^\s*version[-_ ]?\d{1,6}(?!\d).*")
SETTINGS = re.compile(r"(?i)^\s*r[eé]glages.*")
STOCKF = re.compile(r"(?i)^\s*stock[-_ ]?mali[-_ ]?prix.*")
POSTER = re.compile(r"([A-Za-z0-9_-]{20,})")
KEY_OK = re.compile(r"^[A-Za-z0-9_-]{1,80}$")


def get(url, limit):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=25) as r:
        if r.status != 200:
            raise IOError("HTTP %d" % r.status)
        return r.read(limit).decode("utf-8", "replace")


def folder(fid):
    return get("https://drive.google.com/embeddedfolderview?id=" + fid, 4 * 1024 * 1024)


def content(fid):
    """Petit fichier public en JSON, ou None si Drive répond par une page."""
    s = get("https://drive.google.com/uc?export=download&id=" + fid, 128 * 1024).strip().lstrip("\ufeff").strip()
    if not s.startswith("{"):
        return None
    json.loads(s)
    return s


def unescape(s):
    return s.replace("&amp;", "&").replace("&#39;", "'").replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">")


def entries(html):
    """[(id, morceau de page)] dans l'ordre de la page, chaque fichier une fois (comme les .java)."""
    ids, starts = [], []
    for m in FILE.finditer(html):
        if m.group(1) in ids:
            continue
        ids.append(m.group(1))
        starts.append(m.start())
    out = []
    for i, fid in enumerate(ids):
        a = starts[i]
        b = starts[i + 1] if i + 1 < len(ids) else min(len(html), a + 4000)
        out.append((fid, html[a:b]))
    return out


def links(html):
    """Comme Albums.entries : [(sorte, id, titre, date)] ; sorte = file, folder ou doc."""
    found, starts = [], []
    seen = set()
    for m in LINK.finditer(html or ""):
        if m.group(2) in seen:
            continue
        seen.add(m.group(2))
        kind = {"file/d": "file", "drive/folders": "folder"}.get(m.group(1), "doc")
        found.append((kind, m.group(2)))
        starts.append(m.start())
    out = []
    for i, (kind, fid) in enumerate(found):
        a = starts[i]
        b = starts[i + 1] if i + 1 < len(found) else min(len(html), a + 4000)
        chunk = html[a:b]
        tm, mm = TITLE.search(chunk), MOD.search(chunk)
        out.append((kind, fid, unescape(tm.group(1)).strip() if tm else "", unescape(mm.group(1)).strip() if mm else ""))
    return out


def album_photos(es):
    out = []
    for kind, fid, title, _ in es:
        if kind != "file" or len(out) >= MAX_PHOTOS:
            continue
        if title and (TEXT.match(title) or OTHER.match(title)):
            continue
        if title and not IMAGE.match(title) and "." in title[1:] and len(title) - title.rindex(".") <= 5:
            continue
        out.append(fid)
    return out


def album_text_entry(es):
    doc = None
    for e in es:
        if e[0] == "file" and TEXT.match(e[2]):
            return e
        if e[0] == "doc" and doc is None:
            doc = e
    return doc


def clean_text(s):
    s = (s or "").replace("\ufeff", "").replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"[ \t\xa0]+\n", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s).strip()
    if len(s) > MAX_TEXT:
        s = s[:MAX_TEXT].strip() + "…"
    return s


def read_text(entry):
    kind, fid = entry[0], entry[1]
    url = ("https://docs.google.com/document/d/%s/export?format=txt" % fid) if kind == "doc" else ("https://drive.google.com/uc?export=download&id=" + fid)
    s = get(url, 64 * 1024)
    t = s.strip()
    if t.startswith("<!DOCTYPE") or t.lower().startswith("<html"):
        raise IOError("page, pas du texte")
    return s


def albums(root_html, old, page=folder, text=read_text):
    """Comme Albums.build : [{"f","n","ph","d","k"}] ; un dossier illisible garde son ancien album."""
    prev = {o.get("f"): o for o in (old or []) if isinstance(o, dict) and o.get("f")}
    out = []
    for kind, fid, title, _ in links(root_html):
        if kind != "folder":
            continue
        was = prev.get(fid)
        try:
            h = page(fid)
            if not looks_like_folder(h):
                raise IOError("pas un dossier")
            es = links(h)
        except Exception:
            if was:
                out.append(was)
            continue
        ph = album_photos(es)
        d = album_text_entry(es)
        key, txt = ("%s|%s" % (d[1], d[3]), "") if d else ("", "")
        if d:
            if was and was.get("k") == key:
                txt = was.get("d", "")
            else:
                try:
                    txt = clean_text(text(d))
                except Exception:
                    txt, key = (was.get("d", ""), was.get("k", "")) if was else ("", "")
        if ph or txt:
            out.append({"f": fid, "n": title, "ph": ph, "d": txt, "k": key})
    return out


def looks_like_folder(html):
    return bool(html) and ("flip-" in html or "/file/d/" in html)


try:
    from zoneinfo import ZoneInfo
    DRIVE_TZ = ZoneInfo("America/Los_Angeles")
except Exception:  # pas de base des fuseaux : heure du Pacifique d'hiver
    DRIVE_TZ = timezone(timedelta(hours=-8))


def parse_date(s, now_ms, tz=None):
    """Dates courtes de Drive en anglais : « 1:31 pm » (aujourd'hui), « Dec 16 », « Dec 16, 2025 », « 12/16/25 ».
    Vue sans compte, la page de Drive écrit ces dates à l'heure du Pacifique (Californie), pas à l'heure de Bamako :
    vérifié le 19/12/2026 (« 1:19 AM » pour une affiche ajoutée à 09:19 à Bamako)."""
    if not s:
        return 0
    tz = tz or DRIVE_TZ
    s = s.replace("\u202f", " ").replace("\xa0", " ").strip()
    now = datetime.fromtimestamp(now_ms / 1000, tz)
    for fmt, kind in (("%I:%M %p", "time"), ("%b %d, %Y", "full"), ("%m/%d/%y", "full"), ("%b %d", "md")):
        try:
            d = datetime.strptime(s, fmt)
        except ValueError:
            continue
        if kind == "time":
            r = now.replace(hour=d.hour, minute=d.minute, second=0, microsecond=0)
            return min(int(r.timestamp() * 1000), now_ms)
        if kind == "md":
            d = d.replace(year=now.year)
            t = int(d.replace(tzinfo=tz).timestamp() * 1000)
            if t > now_ms + 86400000:
                t = int(d.replace(year=now.year - 1, tzinfo=tz).timestamp() * 1000)
            return t
        return int(d.replace(tzinfo=tz).timestamp() * 1000)
    return 0


def posters(html, seen, now_ms, tz=None):
    """Comme Posters.build : renvoie (liste, vus) ; vus garde quand chaque affiche a été vue la 1re fois."""
    first = not seen
    items = []
    for order, (fid, chunk) in enumerate(entries(html)):
        tm = TITLE.search(chunk)
        name = unescape(tm.group(1)).strip() if tm else ""
        if name and SKIP.match(name):
            continue
        mm = MOD.search(chunk)
        mod = parse_date(unescape(mm.group(1)), now_ms, tz) if mm else 0
        fs = seen.get(fid) or (1 if first else now_ms)
        items.append({"id": fid, "n": name, "t": max(mod, fs), "_o": order, "_fs": fs})
    items.sort(key=lambda x: (-x["t"], x["_o"]))
    new_seen = {it["id"]: it["_fs"] for it in items}
    return [{"id": it["id"], "n": it["n"], "t": it["t"]} for it in items], new_seen


def stock_from(text):
    """Comme Stock.fromFile : {"rupture":[…],"reste":{clé:n}} ou None."""
    try:
        o = json.loads(text.strip())
    except ValueError:
        return None
    if not isinstance(o, dict):
        return None
    m = o.get("stock") if isinstance(o.get("stock"), dict) else o
    out, left = [], {}
    for k, v in list(m.items())[:3000]:
        k = str(k).strip()
        if not KEY_OK.match(k):
            continue
        n = -1
        if isinstance(v, bool):
            pass
        elif isinstance(v, (int, float)):
            if v == int(v):
                n = int(v)
        else:
            sv = str(v).strip().lower()
            if re.fullmatch(r"\d{1,3}", sv):
                n = int(sv)
            elif sv == "rupture":
                n = 0
        if n < 0 or n > 999:
            continue
        keys = [k, "a" + k] if len(k) >= 20 and not k.startswith("a") and KEY_OK.match("a" + k) else [k]
        for key in keys:
            if n == 0:
                out.append(key)
            else:
                left[key] = n
    return {"rupture": out, "reste": left}


def main(dest):
    os.makedirs(dest, exist_ok=True)
    cat_path = os.path.join(dest, "catalogue.json")
    seen_path = os.path.join(dest, "vus.json")
    try:
        with open(cat_path, encoding="utf-8") as f:
            old = json.load(f)
    except (OSError, ValueError):
        old = {}
    try:
        with open(seen_path, encoding="utf-8") as f:
            seen = json.load(f)
    except (OSError, ValueError):
        seen = {}
    now = int(time.time() * 1000)
    cat = {k: old.get(k) for k in ("affiches", "fiches", "stock", "version", "albums")}

    try:
        html = folder(AFFICHES)
        if looks_like_folder(html):
            cat["affiches"], seen = posters(html, seen, now)
            try:
                cat["albums"] = albums(html, old.get("albums"))
            except Exception as e:
                print("albums :", e)
    except Exception as e:  # pas de réseau : on garde l'ancienne liste
        print("affiches :", e)

    try:
        fh = folder(FICHES)
        if looks_like_folder(fh):
            cat["version"] = max([int(v) for v in VERSION.findall(fh)] or [0])
            kept = {o.get("f"): o for o in (old.get("fiches") or []) if isinstance(o, dict) and o.get("f")}
            fiches, stock = [], None
            for fid, chunk in entries(fh):
                tm = TITLE.search(chunk)
                title = tm.group(1).replace("&amp;", "&").strip() if tm else ""
                if STOCKF.match(title):
                    d = content(fid)
                    if d is not None:
                        stock = stock_from(d)
                    continue
                if MARKER.match(title) or SETTINGS.match(title):
                    continue
                o = kept.get(fid)
                if o is None:
                    try:
                        d = content(fid)
                    except Exception:
                        continue  # on réessaie au prochain passage
                    if d is None:
                        continue
                    base = re.sub(r"\.[a-z]{2,4}$", "", re.sub(r"(?i)^fiche[-_ ]*", "", title, count=1), count=1)
                    pm = POSTER.search(base)
                    o = {"f": fid, "p": pm.group(1) if pm else "", "d": d}
                fiches.append(o)
            cat["fiches"] = fiches
            if stock is not None:
                cat["stock"] = stock
            elif not any(STOCKF.match((TITLE.search(c) or [None, ""])[1].strip()) for _, c in entries(fh)):
                cat["stock"] = {"rupture": [], "reste": {}}  # pas de fichier : tout disponible
    except Exception as e:
        print("fiches :", e)

    cat = {k: (v if v is not None else d) for (k, v), d in zip(cat.items(), ([], [], {"rupture": [], "reste": {}}, 0, []))}
    same = all(old.get(k) == cat[k] for k in cat)
    if same and os.path.exists(cat_path):
        print("rien de nouveau")
        return
    cat = {"format": 1, "maj": now, **cat}
    with open(cat_path, "w", encoding="utf-8") as f:
        json.dump(cat, f, ensure_ascii=False, separators=(",", ":"))
    with open(seen_path, "w", encoding="utf-8") as f:
        json.dump(seen, f, separators=(",", ":"))
    print("catalogue mis à jour :", len(cat["affiches"]), "affiches,", len(cat["fiches"]), "fiches,", len(cat["albums"]), "albums")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "donnees")
