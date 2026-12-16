"""Build recipe-card files (PDF + PNG) and a self-contained recipe web page per recipe."""
import base64, html, json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
OUT = HERE.parent  # publish straight to the site folder (repo root)
# card working files go to _build/cards
CARDS = HERE / "cards"
CARDS.mkdir(exist_ok=True)

GREEN = "#3f9b3f"


def card_html(r):
    c = r["card"]
    n_rows = len(c["rows"])
    n_ops = c["ops"]
    # occupancy check: every (op col, row) covered exactly once
    grid = {}
    def claim(col, row, what):
        key = (col, row)
        if key in grid:
            raise SystemExit(f"{r['slug']}: overlap at {key}: {grid[key]} / {what}")
        grid[key] = what
    cells = [x for x in c["cells"] if x[3]]
    for col, r1, r2, label in cells:
        for row in range(r1, r2 + 1):
            claim(col, row, label)
    for c1, c2, r1, r2 in c["blanks"]:
        for col in range(c1, c2 + 1):
            for row in range(r1, r2 + 1):
                claim(col, row, "blank")
    missing = [(col, row) for col in range(1, n_ops + 1) for row in range(1, n_rows + 1) if (col, row) not in grid]
    if missing:
        raise SystemExit(f"{r['slug']}: uncovered cells {missing}")

    e = html.escape
    parts = []
    parts.append(f'<div class="c hdr" style="grid-column:1/{n_ops + 2};grid-row:1">{e(c["header"])}</div>')
    for i, ing in enumerate(c["rows"], start=1):
        parts.append(f'<div class="c ing" style="grid-column:1;grid-row:{i + 1}">{e(ing)}</div>')
    for col, r1, r2, label in cells:
        parts.append(f'<div class="c op" style="grid-column:{col + 1};grid-row:{r1 + 1}/{r2 + 2}">{e(label).replace("–", "\u2060–\u2060")}</div>')
    for c1, c2, r1, r2 in c["blanks"]:
        parts.append(f'<div class="c" style="grid-column:{c1 + 1}/{c2 + 2};grid-row:{r1 + 1}/{r2 + 2}"></div>')

    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><style>
@page {{ size: 5in 3in; margin: 0; }}
html,body {{ margin:0; background:#fff; }}
.card {{ width:480px; height:288px; box-sizing:border-box; padding:8px 9px; display:flex; flex-direction:column; gap:4px;
  font-family:'Roboto Condensed','Roboto','Arial Narrow',sans-serif; font-stretch:condensed; color:#111; }}
.top {{ display:flex; justify-content:space-between; align-items:baseline; gap:8px; }}
h1 {{ margin:0; font-size:13px; line-height:1.1; font-weight:700; }}
.credit {{ margin:0; font-size:8px; line-height:1.1; color:#444; }}
.grid {{ flex:1; min-height:0; display:grid; gap:1px; background:#1a1a1a; border:2px solid {GREEN};
  grid-template-columns:{c['ingredient_col']}px 46px repeat({n_ops - 1}, minmax(0,1fr));
  grid-template-rows:repeat({n_rows + 1}, minmax(0,1fr)); font-size:{c['font']}px; line-height:1.1; }}
.c {{ background:#fff; display:flex; align-items:center; overflow:hidden; }}
.hdr {{ justify-content:center; }}
.ing {{ padding:0 4px; white-space:nowrap; }}
.op {{ justify-content:center; text-align:center; padding:0 1px; }}
</style></head><body><div class="card">
<div class="top"><h1>{e(r['title'])}</h1><p class="credit">{e(c['credit'])}</p></div>
<div class="grid">{''.join(parts)}</div></div></body></html>"""


def b64(path):
    return base64.b64encode(Path(path).read_bytes()).decode()


def page_html(r, png_b64, pdf_b64, photo_b64, font_reg=None, font_bold=None):
    font_reg = font_reg or b64(HERE / 'texgyreadventor-regular.otf')
    font_bold = font_bold or b64(HERE / 'texgyreadventor-bold.otf')
    e = html.escape
    slug = r["slug"]
    from urllib.parse import quote
    tags = "".join(f'<li><a href="index.html?tags={quote(t)}">{e(t)}</a></li>' for t in r["tags"])
    ings = "".join(
        f'<li><label><input type="checkbox"><span>{e(i)}</span></label></li>' for i in r["ingredients"]
    )
    note = f'<p class="note">{e(r["directions_note"])}</p>' if r["directions_note"] else ""
    steps = "".join(f"<li><strong>{e(h)}</strong> {e(b)}</li>" for h, b in r["directions"])
    cites = "".join(f"<dt>{e(s)}</dt><dd>{c}</dd>" for s, c in r["citations"])
    ld = json.dumps({
        "@context": "https://schema.org", "@type": "Recipe", "name": r["title"], "description": r["intro"],
        "author": {"@type": "Person", "name": r["creator"], "url": "https://www.tiktok.com/" + r["handle"]},
        "keywords": ", ".join(r["tags"]), "recipeCategory": r["category"], "recipeCuisine": r["cuisine"],
        "recipeIngredient": r["ingredients"],
        "recipeInstructions": [{"@type": "HowToStep", "name": h.rstrip("."), "text": b} for h, b in r["directions"]],
        "isBasedOn": r["video_url"],
    }, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(r['title'])}</title>
<meta name="description" content="{e(r['intro'])}">
<meta name="keywords" content="{e(', '.join(r['tags']))}">
<script type="application/ld+json">{ld}</script>
<style>
  /* Fallback for visitors without Century Gothic: TeX Gyre Adventor (GUST Font License), a free geometric look-alike. */
  @font-face {{ font-family: "Gothic Fallback"; font-weight: 400; src: url(data:font/otf;base64,{font_reg}) format("opentype"); font-display: swap; }}
  @font-face {{ font-family: "Gothic Fallback"; font-weight: 700; src: url(data:font/otf;base64,{font_bold}) format("opentype"); font-display: swap; }}
  :root {{
    --paper: #faf7f2; --ink: #1f1d1a; --muted: #5f5a52; --line: #e4ddd2;
    --accent: #2f7d32; --accent-ink: #ffffff; --card: #ffffff;
  }}
  * {{ box-sizing: border-box; }}
  html {{ -webkit-text-size-adjust: 100%; }}
  body {{ margin: 0; background: var(--paper); color: var(--ink);
    font: 16px/1.65 "Century Gothic", CenturyGothic, "Gothic Fallback", AppleGothic, sans-serif; }}
  a {{ color: var(--accent); }}
  .wrap {{ max-width: 1040px; margin: 0 auto; padding: 0 24px; }}
  .topnav {{ padding-top: 20px; font-size: 15px; }}
  .topnav a {{ text-decoration: none; font-weight: 700; }}
  .topnav a:hover {{ text-decoration: underline; }}
  header.hero {{ padding: 24px 0 32px; }}
  .hero-grid {{ display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: 40px; align-items: center; }}
  .photo-missing {{ aspect-ratio: 1 / 1; border-radius: 14px; border: 2px dashed var(--line); display: grid; place-items: center;
    color: var(--muted); font-size: 15px; background: var(--card); }}
  .hero img {{ width: 100%; aspect-ratio: 1 / 1; object-fit: cover; border-radius: 14px; display: block;
    box-shadow: 0 1px 2px rgba(0,0,0,.06), 0 8px 24px rgba(0,0,0,.08); }}
  h1, h2 {{ font-family: inherit; font-weight: 700; line-height: 1.15; margin: 0; letter-spacing: -0.01em; }}
  h1 {{ font-size: clamp(32px, 5vw, 48px); text-wrap: balance; }}
  h2 {{ font-size: 26px; margin-bottom: 16px; }}
  .byline {{ color: var(--muted); margin: 12px 0 0; }}
  .intro {{ margin: 16px 0 0; font-size: 18px; text-wrap: pretty; }}
  .tags {{ list-style: none; padding: 0; margin: 20px 0 0; display: flex; flex-wrap: wrap; gap: 8px; }}
  .tags li a {{ display: inline-block; border: 1px solid var(--line); background: var(--card); border-radius: 999px; padding: 3px 11px; font-size: 13px; color: var(--muted); text-decoration: none; }}
  .tags li a:hover {{ border-color: var(--accent); color: var(--accent); }}
  .actions {{ display: flex; flex-wrap: wrap; gap: 12px; margin-top: 24px; }}
  .btn {{ display: inline-flex; align-items: center; gap: 8px; min-height: 44px; padding: 10px 18px; border-radius: 10px;
    font-weight: 600; font-size: 15px; text-decoration: none; border: 1px solid var(--accent); }}
  .btn.primary {{ background: var(--accent); color: var(--accent-ink); }}
  .btn.secondary {{ background: transparent; color: var(--accent); }}
  .btn:hover {{ filter: brightness(.95); }}
  .btn svg {{ width: 18px; height: 18px; }}
  main section {{ padding: 32px 0; border-top: 1px solid var(--line); }}
  .cols {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.5fr); gap: 48px; }}
  ul.ingredients {{ list-style: none; padding: 0; margin: 0; }}
  ul.ingredients li {{ border-bottom: 1px dashed var(--line); }}
  ul.ingredients label {{ display: flex; gap: 12px; align-items: flex-start; padding: 10px 0; cursor: pointer; }}
  ul.ingredients input {{ width: 20px; height: 20px; margin: 3px 0 0; accent-color: var(--accent); flex: none; }}
  ul.ingredients input:checked + span {{ color: var(--muted); text-decoration: line-through; }}
  ol.steps {{ margin: 0; padding: 0; list-style: none; counter-reset: step; }}
  ol.steps li {{ counter-increment: step; position: relative; padding: 0 0 20px 48px; }}
  ol.steps li::before {{ content: counter(step); position: absolute; left: 0; top: 0; width: 32px; height: 32px; border-radius: 50%;
    background: var(--accent); color: var(--accent-ink); font-weight: 600; display: grid; place-items: center; font-size: 15px; }}
  .note {{ background: #fff8e6; border: 1px solid #f0dfb0; border-radius: 10px; padding: 10px 14px; margin: 0 0 20px; font-size: 15px; }}
  .card-preview {{ display: grid; grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr); gap: 40px; align-items: center; }}
  .card-preview img {{ width: 100%; height: auto; display: block; background: #fff; border-radius: 6px;
    box-shadow: 0 1px 2px rgba(0,0,0,.08), 0 10px 30px rgba(0,0,0,.10); }}
  .card-preview p {{ margin: 0 0 16px; color: var(--muted); }}
  details {{ background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 4px 18px; }}
  summary {{ cursor: pointer; font-weight: 600; padding: 12px 0; min-height: 44px; }}
  dl.cites {{ margin: 0 0 12px; }}
  dl.cites dt {{ font-weight: 600; font-size: 14px; margin-top: 12px; }}
  dl.cites dd {{ margin: 2px 0 0; font-size: 15px; overflow-wrap: anywhere; }}
  footer {{ padding: 24px 0 48px; color: var(--muted); font-size: 14px; }}
  @media (max-width: 760px) {{
    header.hero {{ padding-top: 24px; }}
    .hero-grid, .cols, .card-preview {{ grid-template-columns: minmax(0, 1fr); gap: 24px; }}
    .hero img {{ max-width: 300px; order: -1; }}
  }}
  @media print {{
    body {{ background: #fff; font-size: 12pt; }}
    .actions, .card-preview .btns, details, footer {{ display: none; }}
    .hero img {{ max-width: 3in; box-shadow: none; }}
    main section {{ break-inside: avoid; }}
  }}
</style>
</head>
<body>
<nav class="wrap topnav"><a href="index.html">← All recipes</a></nav>
<header class="hero">
  <div class="wrap hero-grid">
    <div>
      <h1>{e(r['title'])}</h1>
      <p class="byline">Recipe by <a href="{e(r['video_url'])}" rel="noopener" target="_blank">{e(r['creator'])}{'' if r['creator'] == r['handle'].lstrip('@') else ' (' + e(r['handle']) + ')'}</a> on TikTok</p>
      <p class="intro">{e(r['intro'])}</p>
      <ul class="tags" aria-label="Tags">{tags}</ul>
      <div class="actions">
        <a class="btn primary" data-dl="pdf" href="data:application/pdf;base64,{pdf_b64}" download="{slug}-recipe-card.pdf">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12"/><path d="m7 10 5 5 5-5"/><path d="M5 21h14"/></svg>
          Download recipe card (PDF)
        </a>
        <a class="btn secondary" href="#card">See the 3 × 5 card</a>
      </div>
    </div>
    {('<img src="data:image/jpeg;base64,' + photo_b64 + '" alt="' + e(r['photo_alt']) + '">') if photo_b64 else '<div class="photo-missing" role="img" aria-label="Photo coming soon">Photo coming soon</div>'}
  </div>
</header>
<main class="wrap">
  <section class="cols" aria-label="Recipe">
    <div>
      <h2>Ingredients</h2>
      <ul class="ingredients">{ings}</ul>
    </div>
    <div>
      <h2>Directions</h2>
      {note}
      <ol class="steps">{steps}</ol>
    </div>
  </section>
  <section id="card">
    <h2>3 × 5 recipe card</h2>
    <div class="card-preview">
      <img src="data:image/png;base64,{png_b64}" alt="Recipe card for {e(r['title'])} in a grid layout: ingredients down the left, each step spanning the ingredients it combines">
      <div class="btns">
        <p>Ingredients run down the left in the order you use them. Each step is a box that spans the ingredients it combines; read left to right. Prints at 5 × 3 in.</p>
        <div class="actions" style="margin-top:0">
          <a class="btn primary" data-dl="pdf" href="data:application/pdf;base64,{pdf_b64}" download="{slug}-recipe-card.pdf">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12"/><path d="m7 10 5 5 5-5"/><path d="M5 21h14"/></svg>
            PDF (for printing)
          </a>
          <a class="btn secondary" data-dl="png" href="data:image/png;base64,{png_b64}" download="{slug}-recipe-card.png">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12"/><path d="m7 10 5 5 5-5"/><path d="M5 21h14"/></svg>
            PNG image
          </a>
        </div>
      </div>
    </div>
  </section>
  <section>
    <h2>Source</h2>
    <p>Adapted from <a href="{e(r['video_url'])}" rel="noopener" target="_blank">{e(r['creator'])}’s TikTok video</a>, posted {e(r['posted'])}. Photo is a frame from the video.</p>
    <details>
      <summary>Cite this video</summary>
      <dl class="cites">{cites}</dl>
    </details>
  </section>
</main>
<footer class="wrap">Recipe and photo belong to {e(r['handle'])}.</footer>
<script>
  // Turn the embedded downloads into Blob links so they save reliably in every browser.
  document.querySelectorAll('a[download]').forEach(function (a) {{
    try {{
      var parts = a.getAttribute('href').split(',');
      var mime = parts[0].slice(5).split(';')[0];
      var bin = atob(parts[1]);
      var bytes = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      a.href = URL.createObjectURL(new Blob([bytes], {{ type: mime }}));
    }} catch (err) {{ /* keep the data: link as a fallback */ }}
  }});
</script>
</body>
</html>
"""


def main():
    recipes = json.loads((HERE / "recipes.json").read_text())
    only = set(sys.argv[1:])
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for r in recipes:
            if only and r["slug"] not in only:
                continue
            slug = r["slug"]
            ch = card_html(r)
            (CARDS / f"{slug}-card.html").write_text(ch)
            page = browser.new_page(viewport={"width": 480, "height": 288}, device_scale_factor=4)
            page.set_content(ch, wait_until="networkidle")
            page.screenshot(path=str(CARDS / f"{slug}-recipe-card.png"), clip={"x": 0, "y": 0, "width": 480, "height": 288})
            page.pdf(path=str(CARDS / f"{slug}-recipe-card.pdf"), width="5in", height="3in", print_background=True,
                     margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
            # report overflowing cells
            over = page.evaluate("""() => [...document.querySelectorAll('.c')]
              .filter(el => el.scrollWidth > el.clientWidth + 1 || el.scrollHeight > el.clientHeight + 1)
              .map(el => el.textContent)""")
            print(slug, "overflow:", over)
            page.close()
            site = page_html(r, b64(CARDS / f"{slug}-recipe-card.png"), b64(CARDS / f"{slug}-recipe-card.pdf"),
                             b64(HERE / r["photo"]) if r.get("photo") else None)
            (OUT / f"{slug}.html").write_text(site)
        browser.close()
    from index_build import build_index
    build_index(recipes)


if __name__ == "__main__":
    main()
