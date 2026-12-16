# Site builder

Everything needed to rebuild the recipe site lives here. Folders starting with `_` are
not published by GitHub Pages, so this stays out of the public site.

- `recipes.json` – every recipe: text, tags, citations and the 3 × 5 card layout
- `*.jpg` – the photo for each recipe (a frame from its video)
- `build.py` – renders each card (PDF + PNG into `cards/`) and writes each recipe page
  and `index.html` to the repository root
- `index_build.py` – the searchable main page with the tag menu
- `texgyreadventor-*.otf` – free Century Gothic look-alike embedded as a fallback font
  (TeX Gyre Adventor, GUST Font License)

To add a recipe: add its entry to `recipes.json`, add its photo, then run
`python3 _build/build.py` (needs Python with Playwright + Chromium, and Pillow).
