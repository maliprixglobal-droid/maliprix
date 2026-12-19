# maliprix
## Version iPhone

L'appli pour iPhone est la même page que l'appli Android, ouverte dans Safari :
https://maliprixglobal-droid.github.io/maliprix/

- `docs/` : le site (publié par GitHub Pages).
- `outils/catalogue.py` : lit les dossiers Google Drive des affiches et des fiches toutes les 15 minutes
  (`.github/workflows/catalogue.yml`) et écrit `docs/donnees/catalogue.json`.
- `outils/construire-web.py` et `web/` : refont `docs/` à partir de la page `index.html` de l'appli Android.
