"""Build index.html: searchable, tag-filterable list of all recipes."""
import base64, html, io, json
from collections import Counter
from pathlib import Path
from PIL import Image

HERE = Path(__file__).parent
OUT = HERE.parent  # publish straight to the site folder (repo root)


def thumb_b64(path, width=520):
    im = Image.open(path).convert("RGB")
    side = min(im.size)
    left, top = (im.width - side) // 2, (im.height - side) // 2
    im = im.crop((left, top, left + side, top + side)).resize((width, width), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=80)
    return base64.b64encode(buf.getvalue()).decode()


def font_b64(name):
    return base64.b64encode((HERE / name).read_bytes()).decode()


def build_index(recipes):
    e = html.escape
    recipes = sorted(recipes, key=lambda r: r["title"])
    counts = Counter(t for r in recipes for t in r["tags"])
    tags_sorted = sorted(counts, key=lambda t: (-counts[t], t.lower()))

    chips = "".join(
        f'<button type="button" class="chip" aria-pressed="false" data-tag="{e(t)}">{e(t)} <span class="n">{counts[t]}</span></button>'
        for t in tags_sorted
    )

    cards = []
    for r in recipes:
        search_text = " ".join([r["title"], r["intro"], r["creator"], r["handle"], " ".join(r["tags"]),
                                " ".join(r["ingredients"])]).lower()
        tag_list = "".join(f"<li>{e(t)}</li>" for t in r["tags"][:6])
        more = len(r["tags"]) - 6
        if more > 0:
            tag_list += f'<li class="more">+{more} more</li>'
        cards.append(f"""
    <li class="recipe" data-tags="{e(json.dumps(r['tags']))}" data-search="{e(search_text)}">
      <a href="{e(r['slug'])}.html">
        {('<img src="data:image/jpeg;base64,' + thumb_b64(HERE / r['photo']) + '" alt="' + e(r['photo_alt']) + '" loading="lazy">') if r.get('photo') else '<div class="no-photo" role="img" aria-label="Photo coming soon">Photo coming soon</div>'}
        <div class="body">
          <h2>{e(r['title'])}</h2>
          <p class="by">{e(r['handle'])} · TikTok</p>
          <p class="intro">{e(r['intro'])}</p>
          <ul class="mini-tags">{tag_list}</ul>
        </div>
      </a>
    </li>""")

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Recipes</title>
<meta name="description" content="Search recipes by name, ingredient or tag, each with a printable 3 × 5 recipe card.">
<style>
  /* Fallback for visitors without Century Gothic: TeX Gyre Adventor (GUST Font License), a free geometric look-alike. */
  @font-face {{ font-family: "Gothic Fallback"; font-weight: 400; src: url(data:font/otf;base64,{font_b64('texgyreadventor-regular.otf')}) format("opentype"); font-display: swap; }}
  @font-face {{ font-family: "Gothic Fallback"; font-weight: 700; src: url(data:font/otf;base64,{font_b64('texgyreadventor-bold.otf')}) format("opentype"); font-display: swap; }}
  :root {{ --paper: #faf7f2; --ink: #1f1d1a; --muted: #5f5a52; --line: #e4ddd2;
    --accent: #2f7d32; --accent-ink: #ffffff; --card: #ffffff; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--paper); color: var(--ink);
    font: 16px/1.6 "Century Gothic", CenturyGothic, "Gothic Fallback", AppleGothic, sans-serif; }}
  .wrap {{ max-width: 1100px; margin: 0 auto; padding: 0 24px; }}
  header.wrap {{ padding-top: 48px; padding-bottom: 8px; }}
  h1 {{ font-size: clamp(32px, 5vw, 46px); line-height: 1.1; margin: 0; letter-spacing: -0.01em; }}
  header p {{ color: var(--muted); margin: 10px 0 0; }}
  .toolbar {{ position: relative; display: flex; gap: 12px; margin: 28px 0 0; }}
  .search {{ position: relative; flex: 1; min-width: 0; }}
  .search svg {{ position: absolute; left: 16px; top: 50%; transform: translateY(-50%); width: 20px; height: 20px; color: var(--muted); }}
  .search input {{ width: 100%; min-height: 52px; padding: 12px 16px 12px 48px; font: inherit; font-size: 17px; color: var(--ink);
    background: var(--card); border: 1px solid #cfc6b8; border-radius: 12px; }}
  .search input:focus {{ outline: 3px solid rgba(47,125,50,.25); border-color: var(--accent); }}
  .tags-btn {{ display: inline-flex; align-items: center; gap: 8px; min-height: 52px; padding: 0 16px; font: inherit; font-size: 16px;
    font-weight: 700; color: var(--ink); background: var(--card); border: 1px solid #cfc6b8; border-radius: 12px; cursor: pointer; white-space: nowrap; }}
  .tags-btn:hover, .tags-btn[aria-expanded="true"] {{ border-color: var(--accent); color: var(--accent); }}
  .tags-btn svg {{ width: 18px; height: 18px; }}
  .tags-btn .chev {{ transition: transform .15s; }}
  .tags-btn[aria-expanded="true"] .chev {{ transform: rotate(180deg); }}
  .badge {{ min-width: 22px; height: 22px; padding: 0 6px; border-radius: 999px; background: var(--accent); color: var(--accent-ink);
    font-size: 13px; display: inline-grid; place-items: center; }}
  .panel {{ position: absolute; z-index: 10; top: calc(100% + 8px); right: 0; width: min(560px, 100%); background: var(--card);
    border: 1px solid var(--line); border-radius: 14px; box-shadow: 0 16px 40px rgba(0,0,0,.14); padding: 16px 18px; }}
  .panel-head {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }}
  .panel-head h2 {{ font-size: 16px; margin: 0; }}
  .filters {{ display: flex; flex-wrap: wrap; gap: 8px; max-height: 50vh; overflow-y: auto; }}
  .panel-foot {{ display: flex; justify-content: space-between; align-items: center; margin-top: 14px; padding-top: 12px; border-top: 1px solid var(--line); }}
  .done {{ font: inherit; font-size: 15px; font-weight: 700; min-height: 40px; padding: 0 18px; border-radius: 10px; border: 0;
    background: var(--accent); color: var(--accent-ink); cursor: pointer; }}
  .link-btn {{ font: inherit; font-size: 14px; background: none; border: 0; color: var(--accent); cursor: pointer; text-decoration: underline; padding: 8px 0; }}
  .active {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
  .pill {{ display: inline-flex; align-items: center; gap: 6px; font: inherit; font-size: 13px; min-height: 30px; padding: 2px 6px 2px 12px; border-radius: 999px;
    background: #e8f3e8; color: var(--accent); border: 1px solid #bfdcbf; cursor: pointer; }}
  .pill span {{ font-size: 16px; line-height: 1; padding: 0 4px; }}
  .status-left {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }}
  .chip {{ font: inherit; font-size: 14px; min-height: 36px; padding: 6px 12px; border-radius: 999px; cursor: pointer;
    border: 1px solid var(--line); background: var(--card); color: var(--ink); }}
  .chip .n {{ color: var(--muted); font-size: 12px; margin-left: 2px; }}
  .chip[aria-pressed="true"] {{ background: var(--accent); border-color: var(--accent); color: var(--accent-ink); }}
  .chip[aria-pressed="true"] .n {{ color: rgba(255,255,255,.8); }}
  .chip:disabled {{ opacity: .45; cursor: default; }}
  .status {{ display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px; align-items: center; margin: 20px 0 16px;
    padding-top: 16px; border-top: 1px solid var(--line); color: var(--muted); font-size: 15px; }}
  .clear {{ font: inherit; font-size: 15px; background: none; border: 0; color: var(--accent); cursor: pointer; text-decoration: underline; padding: 8px 0; }}
  ul.grid {{ list-style: none; padding: 0; margin: 0 0 56px; display: grid; gap: 24px;
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); }}
  .recipe a {{ display: flex; flex-direction: column; height: 100%; color: inherit; text-decoration: none; background: var(--card);
    border: 1px solid var(--line); border-radius: 14px; overflow: hidden; transition: box-shadow .15s, transform .15s; }}
  .recipe a:hover, .recipe a:focus-visible {{ box-shadow: 0 10px 28px rgba(0,0,0,.10); transform: translateY(-2px); }}
  .recipe img {{ width: 100%; aspect-ratio: 4 / 3; object-fit: cover; display: block; }}
  .no-photo {{ aspect-ratio: 4 / 3; display: grid; place-items: center; color: var(--muted); font-size: 14px;
    background: repeating-linear-gradient(45deg, #f3eee6, #f3eee6 10px, #faf7f2 10px, #faf7f2 20px); }}
  .recipe .body {{ padding: 16px 18px 18px; }}
  .recipe h2 {{ font-size: 20px; line-height: 1.2; margin: 0; }}
  .recipe .by {{ color: var(--muted); font-size: 13px; margin: 4px 0 8px; }}
  .recipe .intro {{ margin: 0 0 12px; font-size: 15px; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }}
  .mini-tags {{ list-style: none; padding: 0; margin: 0; display: flex; flex-wrap: wrap; gap: 6px; }}
  .mini-tags li {{ font-size: 12px; color: var(--muted); border: 1px solid var(--line); border-radius: 999px; padding: 2px 9px; }}
  .mini-tags li.more {{ border-style: dashed; }}
  .empty {{ text-align: center; padding: 48px 16px; color: var(--muted); }}
  [hidden] {{ display: none !important; }}
</style>
</head>
<body>
<header class="wrap">
  <h1>Recipes</h1>
  <p>{len(recipes)} recipes, each with a printable 3 × 5 recipe card. Search, or open Tags to narrow the list.</p>
</header>
<main class="wrap">
  <div class="toolbar">
  <div class="search" role="search">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
    <label for="q" class="visually-hidden" style="position:absolute;left:-9999px">Search recipes</label>
    <input id="q" type="search" placeholder="Search recipes" autocomplete="off">
  </div>
  <button type="button" class="tags-btn" id="tagsBtn" aria-expanded="false" aria-controls="tagPanel">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 5h18"/><path d="M6 12h12"/><path d="M10 19h4"/></svg>
    Tags <span class="badge" id="badge" hidden></span>
    <svg class="chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>
  </button>
  <div class="panel" id="tagPanel" role="dialog" aria-label="Filter by tag" hidden>
    <div class="panel-head"><h2>Filter by tag</h2><span class="hint" style="color:var(--muted);font-size:13px">Pick one or more</span></div>
    <div class="filters">{chips}</div>
    <div class="panel-foot">
      <button type="button" class="link-btn" id="clearTags">Clear tags</button>
      <button type="button" class="done" id="done">Show recipes</button>
    </div>
  </div>
  </div>
  <div class="status">
    <div class="status-left"><span id="count" aria-live="polite"></span><div class="active" id="active"></div></div>
    <button type="button" class="clear" id="clear" hidden>Clear search and tags</button>
  </div>
  <ul class="grid" id="grid">{''.join(cards)}
  </ul>
  <p class="empty" id="empty" hidden>No recipes match. Try fewer tags or a different word.</p>
</main>
<script>
(function () {{
  var q = document.getElementById('q');
  var chips = Array.prototype.slice.call(document.querySelectorAll('.chip'));
  var items = Array.prototype.slice.call(document.querySelectorAll('.recipe'));
  var count = document.getElementById('count');
  var empty = document.getElementById('empty');
  var clear = document.getElementById('clear');
  var selected = new Set();
  var btn = document.getElementById('tagsBtn');
  var panel = document.getElementById('tagPanel');
  var badge = document.getElementById('badge');
  var active = document.getElementById('active');
  function openPanel(open) {{
    panel.hidden = !open; btn.setAttribute('aria-expanded', open);
    if (open) {{ var first = panel.querySelector('.chip:not(:disabled)'); if (first) first.focus(); }}
  }}
  btn.addEventListener('click', function () {{ openPanel(panel.hidden); }});
  document.getElementById('done').addEventListener('click', function () {{ openPanel(false); btn.focus(); }});
  document.addEventListener('click', function (ev) {{
    if (!panel.hidden && !panel.contains(ev.target) && !btn.contains(ev.target)) openPanel(false);
  }});
  document.addEventListener('keydown', function (ev) {{
    if (ev.key === 'Escape' && !panel.hidden) {{ openPanel(false); btn.focus(); }}
  }});
  function setTag(t, on) {{
    if (on) selected.add(t); else selected.delete(t);
    chips.forEach(function (c) {{ if (c.dataset.tag === t) c.setAttribute('aria-pressed', on); }});
  }}
  document.getElementById('clearTags').addEventListener('click', function () {{
    Array.from(selected).forEach(function (t) {{ setTag(t, false); }}); update();
  }});
  items.forEach(function (li) {{ li._tags = JSON.parse(li.dataset.tags); }});

  function matches(li, extraTag) {{
    var words = q.value.toLowerCase().trim().split(/\\s+/).filter(Boolean);
    for (var i = 0; i < words.length; i++) if (li.dataset.search.indexOf(words[i]) === -1) return false;
    var need = Array.from(selected); if (extraTag) need.push(extraTag);
    for (var j = 0; j < need.length; j++) if (li._tags.indexOf(need[j]) === -1) return false;
    return true;
  }}

  function update() {{
    var shown = 0;
    items.forEach(function (li) {{ var ok = matches(li); li.hidden = !ok; if (ok) shown++; }});
    count.textContent = shown + (shown === 1 ? ' recipe' : ' recipes') + (selected.size ? ' with:' : '');
    empty.hidden = shown !== 0;
    clear.hidden = !q.value && selected.size === 0;
    badge.hidden = selected.size === 0; badge.textContent = selected.size;
    active.innerHTML = '';
    Array.from(selected).forEach(function (t) {{
      var pb = document.createElement('button');
      pb.type = 'button'; pb.className = 'pill'; pb.setAttribute('aria-label', 'Remove tag ' + t);
      pb.textContent = t;
      var x = document.createElement('span'); x.setAttribute('aria-hidden', 'true'); x.textContent = '×'; pb.appendChild(x);
      pb.addEventListener('click', function () {{ setTag(t, false); update(); }});
      active.appendChild(pb);
    }});
    chips.forEach(function (c) {{
      var t = c.dataset.tag, on = selected.has(t);
      var n = on ? shown : items.filter(function (li) {{ return matches(li, t); }}).length;
      c.querySelector('.n').textContent = n;
      c.disabled = !on && n === 0;
    }});
    var params = new URLSearchParams();
    if (q.value) params.set('q', q.value);
    if (selected.size) params.set('tags', Array.from(selected).join(','));
    var s = params.toString();
    history.replaceState(null, '', s ? '?' + s : location.pathname);
  }}

  chips.forEach(function (c) {{
    c.addEventListener('click', function () {{
      var t = c.dataset.tag;
      if (selected.has(t)) selected.delete(t); else selected.add(t);
      c.setAttribute('aria-pressed', selected.has(t));
      update();
    }});
  }});
  q.addEventListener('input', update);
  clear.addEventListener('click', function () {{
    q.value = ''; selected.clear();
    chips.forEach(function (c) {{ c.setAttribute('aria-pressed', 'false'); }});
    update(); q.focus();
  }});

  // Restore a shared or bookmarked search, e.g. index.html?q=spinach&tags=Pasta
  try {{
    var p = new URLSearchParams(location.search);
    if (p.get('q')) q.value = p.get('q');
    (p.get('tags') || '').split(',').filter(Boolean).forEach(function (t) {{
      chips.forEach(function (c) {{ if (c.dataset.tag === t) {{ selected.add(t); c.setAttribute('aria-pressed', 'true'); }} }});
    }});
  }} catch (err) {{}}
  update();
}})();
</script>
</body>
</html>
"""
    (OUT / "index.html").write_text(page)
    print("index.html written,", len(recipes), "recipes,", len(tags_sorted), "tags")
