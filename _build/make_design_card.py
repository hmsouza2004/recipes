"""Write a Claude Design canvas (project/canvas.json + project/Main.dc.html) for one recipe card.
Usage: python3 make_design_card.py <slug> <out_dir>"""
import json, html, sys
slug, out = sys.argv[1], sys.argv[2]
r = next(x for x in json.load(open(__import__('os').path.join(__import__('os').path.dirname(__file__), 'recipes.json'))) if x['slug'] == slug)
c = r['card']; e = html.escape; n_rows = len(c['rows']); n_ops = c['ops']
W = 'background: #ffffff; display: flex; align-items: center'
parts = [f'<div style="grid-column: 1 / {n_ops+2}; grid-row: 1; {W}; justify-content: center">{e(c["header"])}</div>']
for i, ing in enumerate(c['rows'], 1):
    parts.append(f'<div style="grid-column: 1; grid-row: {i+1}; {W}; padding: 0 4px; white-space: nowrap">{e(ing)}</div>')
for col, r1, r2, label in [x for x in c['cells'] if x[3]]:
    lab = e(label).replace('–', '⁠–⁠')
    parts.append(f'<div style="grid-column: {col+1}; grid-row: {r1+1} / {r2+2}; {W}; justify-content: center; text-align: center; padding: 0 1px">{lab}</div>')
for c1, c2, r1, r2 in c['blanks']:
    parts.append(f'<div style="grid-column: {c1+1} / {c2+2}; grid-row: {r1+1} / {r2+2}; background: #ffffff"></div>')
body = "\n".join(parts)
doc = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{e(r['title'])} Card</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Roboto+Condensed:wght@400;700&amp;display=swap">
<style>
body{{margin:0;background:#ffffff}}
a{{color:#2f7d2f}}a:hover{{color:#1f5a1f}}
</style>
</helmet>
<div style="width: 480px; height: 288px; box-sizing: border-box; padding: 8px 9px; background: #ffffff; font-family: 'Roboto Condensed', 'Arial Narrow', Arial, sans-serif; color: #111111; display: flex; flex-direction: column; gap: 4px">
<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 8px">
<h1 style="margin: 0; font-size: 13px; line-height: 1.1; font-weight: 700; color: #111111">{e(r['title'])}</h1>
<p style="margin: 0; font-size: 8px; line-height: 1.1; color: #444444">{e(c['credit'])}</p>
</div>
<div style="flex: 1; min-height: 0; display: grid; grid-template-columns: {c['ingredient_col']}px 46px repeat({n_ops-1}, minmax(0, 1fr)); grid-template-rows: repeat({n_rows+1}, minmax(0, 1fr)); gap: 1px; background: #1a1a1a; border: 2px solid #3f9b3f; font-size: {c['font']}px; line-height: 1.1">
{body}
</div>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":480,"height":288}}}}'>
class Component extends DCLogic {{
renderVals() {{
return {{}};
}}
}}
</script>
</body>
</html>
'''
open(out + '/project/Main.dc.html', 'w').write(doc)
json.dump({"v":3,"createdOnFiles":{"v":1,"at":"2026-12-16T19:55:00Z"},"title":r['title']+" recipe card","launch":{"view":"canvas"},"pages":[],
  "boards":{"Main.dc.html":{"x":0,"y":0,"w":480,"h":288,"title":"3 × 5 in recipe card"}},"order":["Main.dc.html"],"notes":{},"designSystems":[]},
  open(out + '/project/canvas.json', 'w'), ensure_ascii=False)
print('ok', len(doc))
