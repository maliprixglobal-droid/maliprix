# maliprix
## Version iPhone

L'appli pour iPhone est la même page que l'appli Android, ouverte dans Safari :
https://maliprixglobal-droid.github.io/maliprix/ (branche `gh-pages`, publiée par GitHub Pages).

- `outils/catalogue.py` : lit les dossiers Google Drive des affiches et des fiches toutes les 15 minutes
  (`.github/workflows/catalogue.yml`) et écrit `donnees/catalogue.json` sur la branche `gh-pages`.
- `outils/construire-web.py` et `web/` : refont le site à partir de la page `index.html` de l'appli Android
  (`python3 outils/construire-web.py index.html assets/www dossier-du-site`), puis on le met sur `gh-pages`
  sans toucher à `donnees/`.
