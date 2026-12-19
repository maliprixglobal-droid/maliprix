#!/usr/bin/env python3
"""Construit la version web (iPhone) de Mali Prix Global à partir de la page de l'appli Android.

    python3 construire-web.py INDEX_ANDROID DOSSIER_ASSETS SORTIE

INDEX_ANDROID  : la page index.html de l'appli Android (ex. source-2.6/index.html), la même pour les deux.
DOSSIER_ASSETS : les images et polices de l'appli (assets/www d'une APK : fonts, t, z, logo, b1..b4).
SORTIE         : le dossier du site (celui que GitHub publie, ex. docs/).

La page n'est pas réécrite : on ajoute seulement, dans <head>, l'icône, le manifeste, web.css et
mpg-web.js (qui remplace le pont Java de l'appli). Ainsi chaque amélioration de index.html sert
aux deux versions. Le catalogue (donnees/catalogue.json) n'est jamais écrasé s'il existe.
"""
import hashlib
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(os.path.dirname(HERE), "web")

HEAD = """<meta name="theme-color" content="#0c1a3a">
<meta name="claude:search" content="Mali Prix Global, boutique de Bamako : catalogue d'électroménager, cuisine, informatique et mobilier de bureau avec affiches, prix de gros et de détail, panier et commande sur WhatsApp. Application mobile pour iPhone, à ajouter à l'écran d'accueil.">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Mali Prix">
<meta name="format-detection" content="telephone=no">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="icon" type="image/png" sizes="192x192" href="icone-192.png">
<script src="mpg-web.js"></script>
"""


def main(index, assets, out):
    os.makedirs(out, exist_ok=True)
    for name in ("fonts", "t", "z"):
        src = os.path.join(assets, name)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(out, name), dirs_exist_ok=True)
    for name in ("logo.webp", "b1.webp", "b2.webp", "b3.webp", "b4.webp"):
        shutil.copy2(os.path.join(assets, name), os.path.join(out, name))
    for name in os.listdir(WEB):
        if name != "sw.js":
            shutil.copy2(os.path.join(WEB, name), os.path.join(out, name))

    with open(index, encoding="utf-8") as f:
        html = f.read()
    title = "<title>Mali Prix Global</title>\n"
    if title not in html or "</head>" not in html:
        sys.exit("index.html inattendu : balise <title> ou </head> introuvable")
    html = html.replace(title, title + HEAD, 1)
    html = html.replace("</head>", '<link rel="stylesheet" href="web.css">\n</head>', 1)
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)

    data = os.path.join(out, "donnees")
    os.makedirs(data, exist_ok=True)
    cat = os.path.join(data, "catalogue.json")
    if not os.path.exists(cat):
        with open(cat, "w", encoding="utf-8") as f:
            json.dump({"format": 1, "maj": 0, "affiches": [], "fiches": [], "stock": {"rupture": [], "reste": {}}, "version": 0}, f)
    open(os.path.join(out, ".nojekyll"), "w").close()

    # Le numéro du service worker change dès qu'un fichier de l'appli change : les téléphones prennent la nouvelle copie.
    h = hashlib.sha256()
    for root, _, files in sorted(os.walk(out)):
        if os.path.relpath(root, out).startswith("donnees"):
            continue
        for fn in sorted(files):
            if fn == "sw.js":
                continue
            p = os.path.join(root, fn)
            h.update(os.path.relpath(p, out).encode())
            with open(p, "rb") as f:
                h.update(f.read())
    with open(os.path.join(WEB, "sw.js"), encoding="utf-8") as f:
        sw = f.read().replace("__VERSION__", h.hexdigest()[:12])
    with open(os.path.join(out, "sw.js"), "w", encoding="utf-8") as f:
        f.write(sw)
    print("site prêt dans", out, "(version", h.hexdigest()[:12] + ")")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
