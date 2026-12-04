"""Write docs/index.html: the review queue, then what the diagnostic found.

Every number comes from data/metrics.json, data/review/label_compare.json and
data/review/reasoner_score*.json. Run scripts/build_queue.py first.
Run: .venv/bin/python scripts/build_demo.py
"""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
M = json.loads((ROOT / "data/metrics.json").read_text())
L = json.loads((ROOT / "data/review/label_compare.json").read_text())
R1 = json.loads((ROOT / "data/review/reasoner_score_v1.json").read_text())
R2 = json.loads((ROOT / "data/review/reasoner_score.json").read_text())
Q = json.loads((ROOT / "docs/queue.json").read_text())
A = M["allergen"]
RU = M["rules"]
F = M["fields"]


def n(x):
    return f"{x:,}"


feed = sum(q["source"] == "feed" for q in Q)
photo = len(Q) - feed

# Signature visual: every US listing, split by whether a supplier record exists, drawn to scale.
total = M["off_us_products"]
with_feed = M["matched"]
without = M["no_supplier_record"]
W = 1000
w1 = round(W * with_feed / total)
bar = f"""<svg class="split" viewBox="0 0 {W} 150" role="img" aria-label="{n(total)} US listings: {n(with_feed)} have a supplier record, {n(without)} do not">
<rect x="0" y="34" width="{w1 - 3}" height="46" rx="8" class="s1"/>
<rect x="{w1 + 3}" y="34" width="{W - w1 - 3}" height="46" rx="8" class="s2"/>
<text x="0" y="22" class="lab">With a supplier record</text>
<text x="{w1 + 3}" y="22" class="lab">No supplier record</text>
<text x="14" y="64" class="num">{n(with_feed)}</text>
<text x="{w1 + 17}" y="64" class="num inv">{n(without)}</text>
<text x="0" y="110" class="cap">Fill the listing from the feed and check</text>
<text x="0" y="130" class="cap">allergens with rules: no AI needed</text>
<text x="{w1 + 3}" y="110" class="cap">Read the label photo with Claude Haiku 5.5,</text>
<text x="{w1 + 3}" y="130" class="cap">then the same allergen rules and a person</text>
</svg>"""

lc_o, lc_h = L["opus"], L["haiku"]
page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Product content desk</title>
<meta name="description" content="A review queue for grocery product listings. On public data, {F['ingredients']['listing_missing_pct']}% of listings lack the ingredients their supplier sent, and about {A['estimated_real_pct']}% show incomplete allergen information.">
<style>
.head h1{{margin:40px 0 14px}}
.head .lead{{max-width:40em}}
/* the queue: list on the left, the item on the right */
.desk{{margin:32px 0 0;border:1px solid var(--rule);border-radius:16px;background:#f7f7f5;overflow:hidden}}
.dhead{{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px 20px;padding:14px 18px;border-bottom:1px solid var(--rule)}}
.dhead .seg{{margin:0}}
.prog{{font:400 13px/1.3 var(--mono);color:var(--ink-2)}}
.panes{{display:grid;grid-template-columns:minmax(0,320px) minmax(0,1fr);min-height:560px}}
.list{{border-right:1px solid var(--rule);overflow:auto;max-height:660px;background:var(--paper)}}
.row{{all:unset;box-sizing:border-box;display:block;width:100%;padding:12px 16px;border-bottom:1px solid var(--rule-soft);cursor:pointer}}
.row:hover{{background:#f7f7f5}}
.row[aria-current=true]{{background:var(--green-wash)}}
.row:focus-visible{{outline:2px solid var(--ink);outline-offset:-2px}}
.row b{{display:block;font:500 14px/1.35 var(--sans);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.row span{{display:flex;flex-wrap:wrap;gap:4px 8px;margin-top:5px;font:400 12px/1.3 var(--mono);color:var(--ink-2)}}
.row .done{{color:var(--green-deep)}}
.item{{padding:22px 24px;min-width:0}}
.item h2{{all:unset;display:block;font:300 24px/1.2 var(--serif)}}
.meta{{display:flex;flex-wrap:wrap;gap:6px 14px;margin:8px 0 18px;font:400 12px/1.4 var(--mono);color:var(--ink-2)}}
.case{{display:inline-flex;align-items:center;min-height:24px;padding:0 10px;border-radius:999px;font:500 12px/1 var(--mono);border:1px solid var(--ink)}}
.case.c-tag{{background:var(--ink);color:var(--paper)}}
.case.c-false{{border-style:dashed;color:var(--ink-2);border-color:var(--ink-2)}}
.case.c-photo{{background:var(--green-wash);color:var(--green-deep);border-color:transparent}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}
.txt{{background:var(--paper);border:1px solid var(--rule);border-radius:12px;padding:14px 16px;min-width:0}}
.txt h3{{margin:0 0 8px;font:500 13px/1.3 var(--sans)}}
.txt p{{margin:0;font-size:14px;line-height:1.55;max-height:220px;overflow:auto;overflow-wrap:anywhere}}
.txt .tags{{margin-top:10px;font:400 12px/1.4 var(--mono);color:var(--ink-2)}}
mark{{background:var(--green-wash);color:var(--ink);border-bottom:2px solid var(--green);padding:0 1px;border-radius:2px}}
.photo{{display:block;width:100%;max-height:300px;object-fit:contain;border-radius:8px;background:#f7f7f5}}
.why{{margin:16px 0 0;padding:14px 16px;border-radius:12px;border:1px solid var(--rule);background:var(--paper)}}
.why h3{{margin:0 0 4px;font:500 13px/1.3 var(--sans)}}
.why p{{margin:0;font-size:15px;line-height:1.5}}
.why small{{display:block;margin-top:8px;color:var(--ink-2);font-size:12.5px}}
.acts{{display:flex;flex-wrap:wrap;gap:10px;margin-top:16px;align-items:center}}
.acts button{{min-height:38px;padding:0 16px;border-radius:999px;border:1px solid var(--ink);background:var(--paper);color:var(--ink);font:500 14px/1 var(--sans);cursor:pointer}}
.acts button.yes{{background:var(--ink);color:var(--paper)}}
.acts button:hover{{transform:translateY(-1px)}}
.acts .st{{font:400 13px/1.3 var(--mono);color:var(--ink-2)}}
/* findings */
.stats{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:18px 0 0}}
.stat{{border:1px solid var(--rule);border-radius:16px;background:#f7f7f5;padding:18px 18px 16px}}
.stat b{{display:block;font:300 40px/1 var(--serif);font-variant-numeric:tabular-nums}}
.stat span{{display:block;margin-top:8px;font-size:14px;line-height:1.4;color:var(--ink-2)}}
.split{{width:100%;height:auto;display:block;margin:18px 0 6px}}
.split .s1{{fill:var(--green-wash);stroke:var(--green)}}
.split .s2{{fill:var(--ink)}}
.split .lab{{font:500 15px var(--sans);fill:var(--ink)}}
.split .num{{font:300 26px var(--serif);fill:var(--ink);font-variant-numeric:tabular-nums}}
.split .num.inv{{fill:var(--paper)}}
.split .cap{{font:400 14px var(--sans);fill:var(--ink-2)}}
.t td.r,.t th.r{{text-align:right;font-variant-numeric:tabular-nums}}
.point{{font-size:17px;max-width:40em}}
.layout{{display:grid;grid-template-columns:minmax(0,1fr) 270px;gap:56px;align-items:start;margin-top:8px}}
.side{{position:sticky;top:24px;margin-top:64px;display:grid;gap:22px;font-size:14px;color:var(--ink-2)}}
.side h3{{margin:0 0 6px;font:500 13px/1.3 var(--sans);color:var(--ink)}}
.side p{{margin:0}}
.side nav a{{display:block;padding:5px 0;color:var(--ink-2);text-decoration:none;border-bottom:1px solid var(--rule-soft)}}
.side nav a:hover{{color:var(--ink)}}
.side pre{{font-size:12px;margin:6px 0 0;white-space:pre-wrap}}
.seg{{display:flex;width:fit-content;max-width:100%;flex-wrap:wrap;gap:2px;padding:3px;border:1px solid var(--rule);border-radius:999px;background:var(--paper)}}
.seg button{{min-height:32px;padding:0 13px;border:0;border-radius:999px;background:transparent;color:var(--ink-2);font:500 13.5px/1 var(--sans);cursor:pointer}}
.seg button span{{font-weight:400;opacity:.8}}
.seg button[aria-checked=true]{{background:var(--ink);color:var(--paper)}}
.seg i{{font-style:normal}}.seg .sm{{display:none}}
@media (max-width:1000px){{
 .layout{{grid-template-columns:minmax(0,1fr);gap:0}}
 .side{{position:static;margin-top:48px}}
 .stats{{grid-template-columns:repeat(2,minmax(0,1fr))}}
}}
@media (max-width:760px){{
 .panes{{grid-template-columns:minmax(0,1fr)}}
 .list{{max-height:260px;border-right:0;border-bottom:1px solid var(--rule)}}
 .two{{grid-template-columns:minmax(0,1fr)}}
 .item{{padding:18px}}
 .seg .lg{{display:none}}.seg .sm{{display:inline}}.seg button{{padding:0 11px}}
 .split .cap{{font-size:22px}}.split .lab{{font-size:22px}}
}}
@media (prefers-reduced-motion:reduce){{.acts button:hover{{transform:none}}}}
</style></head><body><main>

<div class="head">
<h1>Product content desk</h1>
<p class="lead">A review queue for a grocery store's product listings. It checks each listing against the supplier's data, or reads the label photo when there is no supplier data, and sends every allergen question to a person.</p>
</div>

<section class="desk" aria-label="Review queue">
  <div class="dhead">
    <div class="seg" role="radiogroup" aria-label="Show">
      <button type="button" role="radio" aria-checked="true" data-f="all">All&nbsp; <span>{len(Q)}</span></button>
      <button type="button" role="radio" aria-checked="false" data-f="feed"><i class="lg">Supplier feed</i><i class="sm">Feed</i>&nbsp; <span>{feed}</span></button>
      <button type="button" role="radio" aria-checked="false" data-f="photo"><i class="lg">Label photos</i><i class="sm">Photos</i>&nbsp; <span>{photo}</span></button>
    </div>
    <span class="prog" id="prog" aria-live="polite"></span>
  </div>
  <div class="panes">
    <div class="list" id="list" role="listbox" aria-label="Items to review"></div>
    <div class="item" id="item" aria-live="polite"></div>
  </div>
</section>

<div class="layout">
<div class="content">
  <h2 id="found">What the diagnostic found</h2>
  <p class="point">On {n(M['independent'])} products where the supplier's record and a public listing were built separately, most of what the supplier sent never reached the listing.</p>
  <div class="stats">
    <div class="stat"><b>{F['ingredients']['listing_missing_pct']}%</b><span>of listings have no ingredients, though the supplier sent them for every product</span></div>
    <div class="stat"><b>{M['supplier_changed_after_listing_edit_pct']}%</b><span>of listings were last edited before the supplier's latest change</span></div>
    <div class="stat"><b>{A['estimated_real_pct']}%</b><span>show incomplete allergen information (likely {A['estimated_real_pct_low']}% to {A['estimated_real_pct_high']}%), from a hand check</span></div>
    <div class="stat"><b>{M['no_supplier_record_pct']}%</b><span>of US listings have no supplier record at all, so the label photo is the only source</span></div>
  </div>

  <h2 id="split">Two kinds of listing, two fixes</h2>
  <p class="point">Every US listing in the data, to scale. Where the supplier's record exists, the fix is copying and checking. Where it doesn't, someone has to read the label, and that is the job for AI.</p>
  {bar}

  <h2 id="rules">Rules first, AI second</h2>
  <p class="point">Allergen screening turned out to be a rules job. A naive keyword check is wrong half the time; a rules file that knows the look-alikes (cocoa butter, plant milks, refined oils, may-contain warnings) is right on {RU['holdout_precision_pct']:.0f}% of its flags on products it was never written against.</p>
  <div class="scroll"><table class="t"><thead><tr><th>Check</th><th>Tested on</th><th class="r">Result</th></tr></thead><tbody>
    <tr><td>Naive keyword screen</td><td>100 products, hand-checked</td><td class="r">{A['sample_real']} of 100 flags real</td></tr>
    <tr><td>Careful rules file</td><td>50 fresh products, hand-checked</td><td class="r">{RU['holdout_real']} of {RU['holdout']} flags real</td></tr>
    <tr><td>Claude Haiku 5.5 sorting each flag, first prompt</td><td>{R1['scored']} hand-checked flags</td><td class="r">{R1['agree']} agree; {len(R1['real_gaps_called_false_alarm'])} real gaps dismissed</td></tr>
    <tr><td>Same, prompt revised to never dismiss when unsure</td><td>the same {R2['scored']}</td><td class="r">{R2['agree']} agree; {len(R2['real_gaps_called_false_alarm'])} real gap dismissed</td></tr>
  </tbody></table></div>
  <p class="note">The revised prompt agrees less often, because it sends more false alarms to the reviewer instead of dismissing real gaps. That is the right trade for a safety field. It was revised after seeing these products, so its row is optimistic. It also found something new: on 11 flags the supplier and the listing describe different products under one barcode.</p>

  <h2 id="labels">Reading labels</h2>
  <p class="point">For listings with no supplier record, two Claude models read all {L['photos_both_read']} English label photos in a public test set, where a person had marked the ingredient list.</p>
  <div class="scroll"><table class="t"><thead><tr><th></th><th class="r">Claude Opus 5.5</th><th class="r">Claude Haiku 5.5</th></tr></thead><tbody>
    <tr><td>Real allergens lost</td><td class="r">0</td><td class="r">0</td></tr>
    <tr><td>Allergens added (printed on the label, missed by the marked list)</td><td class="r">{len(lc_o['allergen_added'])}</td><td class="r">{len(lc_h['allergen_added'])}</td></tr>
    <tr><td>Median word match with the marked list</td><td class="r">{lc_o['median_f1']}</td><td class="r">{lc_h['median_f1']}</td></tr>
    <tr><td>Lists flagged as partly unreadable</td><td class="r">{lc_o['marked_incomplete']}</td><td class="r">{lc_h['marked_incomplete']}</td></tr>
    <tr><td>Cost per photo</td><td class="r">${lc_o['cost_per_photo']:.4f}</td><td class="r">${lc_h['cost_per_photo']:.4f}</td></tr>
  </tbody></table></div>
  <p class="note">One apparent loss is an error in the marked list: a fold hid part of "soybean oil" and the marked text reads "SOYBEAN OSALT". Both models read "soybean oil", marked the fold, and flagged the list. Haiku matched Opus on every allergen at about 3% of the cost, so the queue uses Haiku.</p>

  <h2 id="owns">What a person still owns</h2>
  <p class="point">Every allergen change, before a shopper sees it. Every flag the model calls a false alarm, which a reviewer dismisses or overrules. And any barcode whose supplier record and listing describe different products.</p>
</div>

<aside class="side" aria-label="About this build">
  <nav aria-label="On this page"><a href="#found">What the diagnostic found</a><a href="#split">Two kinds of listing</a><a href="#rules">Rules first, AI second</a><a href="#labels">Reading labels</a><a href="#owns">What a person still owns</a></nav>
  <div><h3>Data</h3><p>Nothing here is synthetic. Supplier records: USDA FoodData Central, Branded Foods (public domain). Listings, label photos and the marked ingredient lists: Open Food Facts (ODbL; photos CC BY-SA). No store's data is used; "the store" is a stand-in. Hand checks of 150 allergen flags are mine.</p></div>
  <div><h3>Run it yourself</h3><p>Python 3.10+, DuckDB. The model steps need an Anthropic API key; the diagnostic does not.</p><pre>python scripts/prepare.py
python scripts/metrics.py
python scripts/build_queue.py
python scripts/build_demo.py</pre></div>
  <div><h3>Read the work</h3><p><a href="https://github.com/pg2342-hub/product-content-desk/blob/main/docs/diagnostic.md">The diagnostic</a> and <a href="https://github.com/pg2342-hub/product-content-desk/blob/main/docs/brief.md">the requirements brief</a>.</p></div>
  <div><a class="pill" href="https://github.com/pg2342-hub/product-content-desk">Code on GitHub</a></div>
</aside>
</div>
</main>
<script id="q" type="application/json">{html.escape(json.dumps(Q, separators=(",", ":")), quote=False)}</script>
<script>
const Q = JSON.parse(document.getElementById('q').textContent);
const KEY = 'pcd.decisions';
let D = {{}}; try {{ D = JSON.parse(localStorage.getItem(KEY) || '{{}}'); }} catch (e) {{}}
const save = () => {{ try {{ localStorage.setItem(KEY, JSON.stringify(D)); }} catch (e) {{}} }};
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}})[c]);
const NAMES = {{milk:'milk', eggs:'egg', fish:'fish', crustaceans:'shellfish', nuts:'tree nuts', peanuts:'peanuts', gluten:'wheat', soybeans:'soy', 'sesame-seeds':'sesame'}};
const CASE = {{'tag missing':['Tag missing','c-tag'], 'listing text incomplete':['Text incomplete',''], 'different product':['Different product',''], 'false alarm':['Model: false alarm','c-false'], 'read from photo':['Read from photo','c-photo']}};
function mark(text, words) {{
  let out = esc(text);
  for (const w of [...new Set(words)].filter(Boolean).sort((a, b) => b.length - a.length)) {{
    const re = new RegExp('(?<![\\\\w>])(' + w.replace(/[.*+?^${{}}()|[\\]\\\\]/g, '\\\\$&') + ')(?![\\\\w<])', 'gi');
    out = out.replace(re, '<mark>$1</mark>');
  }}
  return out;
}}
let filter = 'all', cur = null;
const shown = () => Q.filter(q => filter === 'all' || q.source === filter);
function progress() {{
  const n = Object.keys(D).length;
  document.getElementById('prog').textContent = n ? n + ' of ' + Q.length + ' reviewed in this browser' : Q.length + ' items to review';
}}
function list() {{
  const el = document.getElementById('list');
  el.innerHTML = shown().map(q => {{
    const [label] = CASE[q.case] || [q.case];
    const al = Object.keys(q.flags).map(a => NAMES[a] || a).join(', ') || 'no allergen found';
    const d = D[q.id] ? '<em class="done">' + (D[q.id] === 'approve' ? 'approved' : 'dismissed') + '</em>' : '';
    return '<button class="row" role="option" data-id="' + esc(q.id) + '" aria-current="' + (cur === q.id) + '"><b>' + esc(q.name) + '</b><span>' + esc(label) + ' · ' + esc(al) + ' ' + d + '</span></button>';
  }}).join('');
  el.querySelectorAll('.row').forEach(b => b.addEventListener('click', () => show(b.dataset.id)));
}}
function show(id) {{
  cur = id; const q = Q.find(x => x.id === id); const [label, cls] = CASE[q.case] || [q.case, ''];
  const words = Object.values(q.flags);
  const al = Object.keys(q.flags).map(a => NAMES[a] || a);
  let body = '';
  if (q.source === 'feed') {{
    body = '<div class="two"><div class="txt"><h3>Supplier sent' + (q.supplier_date ? ' (' + q.supplier_date + ')' : '') + '</h3><p>' + mark(q.supplier, words) + '</p></div>'
      + '<div class="txt"><h3>Listing shows' + (q.listing_date ? ' (edited ' + q.listing_date + ')' : '') + '</h3><p>' + mark(q.listing, words) + '</p><div class="tags">Allergen tags: ' + esc(q.listing_tags.map(a => NAMES[a] || a).join(', ') || 'none') + '</div></div></div>'
      + '<div class="why"><h3>Why it is flagged</h3><p>' + esc(q.reason) + '</p><small>Written by Claude Haiku 5.5. Hand check: ' + esc(q.hand === q.case || (q.case === 'different product' && q.hand === 'listing text incomplete') ? 'agrees' : 'says ' + q.hand) + '.</small></div>';
  }} else {{
    body = '<div class="two"><div class="txt"><h3>Label photo</h3><img class="photo" loading="lazy" src="' + esc(q.image.replace('.jpg', '.400.jpg')) + '" alt="Label photo of ' + esc(q.name) + '"></div>'
      + '<div class="txt"><h3>Read by Claude Haiku 5.5</h3><p>' + mark(q.read, words) + '</p></div></div>'
      + '<div class="why"><h3>' + (q.complete ? 'Read in full' : 'Partly unreadable') + '</h3><p>' + esc(q.note || (al.length ? 'The rules check found ' + al.join(', ') + ' in this reading.' : 'No major allergen in this reading.')) + '</p></div>';
  }}
  const st = D[id] ? '<span class="st">' + (D[id] === 'approve' ? 'Approved' : 'Dismissed') + ' in this browser</span>' : '';
  document.getElementById('item').innerHTML = '<h2>' + esc(q.name) + '</h2><div class="meta"><span class="case ' + cls + '">' + esc(label) + '</span><span>Barcode ' + esc(q.id) + '</span><span>' + (al.length ? 'Allergens: ' + esc(al.join(', ')) : 'No allergen flagged') + '</span></div>' + body
    + '<div class="acts"><button type="button" class="yes" data-a="approve">' + (q.source === 'feed' ? 'Approve the fix' : 'Approve the reading') + '</button><button type="button" data-a="dismiss">Dismiss</button>' + st + '</div>';
  document.querySelectorAll('.acts button').forEach(b => b.addEventListener('click', () => {{
    D[id] = b.dataset.a; save(); progress();
    const s = shown(); const i = s.findIndex(x => x.id === id);
    const next = s.slice(i + 1).find(x => !D[x.id]) || s[i];
    list(); show(next.id);
  }}));
  list();
}}
document.querySelectorAll('.seg button').forEach(b => b.addEventListener('click', () => {{
  document.querySelectorAll('.seg button').forEach(x => x.setAttribute('aria-checked', String(x === b)));
  filter = b.dataset.f; const s = shown(); list(); show((s.find(x => x.id === cur) || s[0]).id);
}}));
progress(); show(Q[0].id);
</script></body></html>
"""
(ROOT / "docs/index.html").write_text(page)
print("wrote docs/index.html", len(page) // 1024, "KB")
