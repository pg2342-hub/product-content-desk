"""Build the review queue the demo page shows, and score the reasoner against the hand checks.

Feed items: the 150 hand-checked products (data/review/allergen_sample*.jsonl and holdout*.jsonl).
Each gets a reason from desk/reasoner.py (cached in data/review/reasons.jsonl, so a rerun is free).
Photo items: the label readings in data/review/label_eval_haiku.jsonl.

Writes docs/queue.json and data/review/reasoner_score.json.
Run: .venv/bin/python scripts/build_queue.py
"""
import json
import os
from datetime import datetime, timezone
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from desk.rules import declared  # noqa: E402

REVIEW = ROOT / "data/review"
CACHE = REVIEW / "reasons.jsonl"
HAND = {"listing text has it, tag missing": "tag missing", "listing text lacks it": "listing text incomplete",
        "keyword false positive": "false alarm", "unclear": "unclear"}


def load_env():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            k, _, v = line.partition("=")
            if k.strip() and v.strip():
                os.environ.setdefault(k.strip(), v.strip())


def jl(path):
    return [json.loads(line) for line in path.open()]


def text(v):
    try:
        return " ".join(e["text"] or "" for e in v).strip()
    except TypeError:
        return ""


# The 150 hand-checked feed products, with what was flagged and the hand verdict.
items = []
for s, v in zip(jl(REVIEW / "allergen_sample.jsonl"), jl(REVIEW / "allergen_sample_verdicts.jsonl")):
    items.append({"gtin": s["gtin"], "flagged": s["missing"], "listing_tags": s["listing_tags"],
                  "supplier": s["supplier_ingredients"], "listing": s["listing_ingredients"],
                  "hand": HAND[v["verdict"]], "hand_note": v["note"], "sample": "first 100 (naive screen)"})
for s, v in zip(jl(REVIEW / "holdout_sample.jsonl"), jl(REVIEW / "holdout_verdicts.jsonl")):
    items.append({"gtin": s["gtin"], "flagged": s["flagged"], "listing_tags": s["listing_tags"],
                  "supplier": s["supplier_ingredients"], "listing": s["listing_ingredients"],
                  "hand": HAND[v["verdict"]], "hand_note": v["note"], "sample": "50 fresh (careful rules)"})

# Names and dates for each product.
gtins = [i["gtin"] for i in items]
meta = duckdb.connect().execute(f"""select gtin, product_name, brands, modified_date, last_modified_t
  from '{ROOT / "data/work/pairs.parquet"}' where gtin in (select unnest(?))""", [gtins]).df()
meta = {r.gtin: r for r in meta.itertuples()}

# Reasons: cached, so only new products cost anything.
cache = {r["gtin"]: r for r in jl(CACHE)} if CACHE.exists() else {}
todo = [i for i in items if i["gtin"] not in cache]
spent = 0.0
if todo:
    load_env()
    import anthropic
    from desk.reasoner import explain
    client = anthropic.Anthropic()
    with CACHE.open("a") as f:
        for i in todo:
            r = explain(i["supplier"], i["listing"], i["listing_tags"], i["flagged"], client=client)
            row = {"gtin": i["gtin"], "case": r.case, "reason": r.reason, "cost_usd": round(r.cost_usd, 6)}
            f.write(json.dumps(row) + "\n")
            cache[i["gtin"]] = row
            spent += r.cost_usd
    print(f"reasons written for {len(todo)} products, ${spent:.3f}")

# Score the model's case against the hand verdict.
scored = [i for i in items if i["hand"] != "unclear"]


def same(model_case, hand):
    # A mismatched product is one way the listing's text can lack the allergen.
    return model_case == hand or (model_case == "different product" and hand == "listing text incomplete")


agree = [i for i in scored if same(cache[i["gtin"]]["case"], i["hand"])]
by_hand = {}
for i in scored:
    d = by_hand.setdefault(i["hand"], {"n": 0, "agree": 0, "model_said": {}})
    d["n"] += 1
    d["agree"] += same(cache[i["gtin"]]["case"], i["hand"])
    said = cache[i["gtin"]]["case"]
    d["model_said"][said] = d["model_said"].get(said, 0) + 1
real = [i for i in scored if i["hand"] != "false alarm"]
missed_real = [i["gtin"] for i in real if cache[i["gtin"]]["case"] == "false alarm"]
score = {"scored": len(scored), "agree": len(agree), "agree_pct": round(100 * len(agree) / len(scored), 1),
         "by_hand_verdict": by_hand, "real_gaps_called_false_alarm": missed_real,
         "cost_usd_total": round(sum(cache[i["gtin"]]["cost_usd"] for i in items), 4)}
(REVIEW / "reasoner_score.json").write_text(json.dumps(score, indent=1))
print(json.dumps(score, indent=1))


def first_text(v):
    try:
        return next((e["text"].strip() for e in v if e["text"] and e["text"].strip()), "")
    except TypeError:
        return ""


def name_of(m):
    # Product name only: brands are left out, so no real business reads as the store in this demo.
    return first_text(m.product_name) if m is not None else ""


# The queue: what the careful rules flag, as a reviewer would see it.
queue = []
for i in items:
    flags = {a: w for a, w in declared(i["supplier"]).items() if a not in set(i["listing_tags"])}
    if not flags:
        continue  # the careful rules would not have sent this one to a person
    m, c = meta.get(i["gtin"]), cache[i["gtin"]]
    queue.append({
        "id": i["gtin"], "source": "feed", "name": name_of(m) or f"Product {i['gtin'].lstrip('0')}",
        "flags": flags, "listing_tags": i["listing_tags"], "supplier": i["supplier"], "listing": i["listing"],
        "supplier_date": str(m.modified_date)[:10] if m is not None and m.modified_date else None,
        "listing_date": None if m is None or not m.last_modified_t else
        datetime.fromtimestamp(int(m.last_modified_t), timezone.utc).strftime("%Y-%m-%d"),
        "case": c["case"], "reason": c["reason"], "hand": i["hand"], "hand_note": i["hand_note"],
    })

# Photo items: label readings for products with no supplier record.
off = duckdb.connect()
for r in jl(REVIEW / "label_eval_haiku.jsonl"):
    flags = declared(r["read"])
    queue.append({
        "id": r["barcode"], "source": "photo", "name": None, "image": r["image"],
        "flags": flags, "read": r["read"], "complete": r["complete"], "note": r["note"],
        "case": "read from photo",
    })
names = dict(off.execute(f"""select code, product_name from '{ROOT / "data/work/off_us.parquet"}'
  where code in (select unnest(?))""", [[q["id"] for q in queue if q["source"] == "photo"]]).fetchall())
for q in queue:
    if q["source"] == "photo":
        q["name"] = first_text(names.get(q["id"])) or f"Product {q['id'].lstrip('0')}"

# Source text arrives HTML-escaped, sometimes with markup ("&amp;", <span class="allergen">): clean it.
import html as _html  # noqa: E402
import re as _re  # noqa: E402


def clean_text(t):
    return _re.sub(r"\s+", " ", _re.sub(r"<[^>]+>", " ", _html.unescape(_html.unescape(t or "")))).strip()


for q in queue:
    for k in ("name", "supplier", "listing", "read", "note"):
        if q.get(k):
            q[k] = clean_text(q[k])

# Real gaps first, then photo readings (unreadable ones first), the model's false alarms last.
ORDER = {"tag missing": 0, "listing text incomplete": 1, "different product": 2, "read from photo": 3, "false alarm": 4}
queue.sort(key=lambda q: (ORDER[q["case"]], q.get("complete", True), -len(q["flags"])))

(ROOT / "docs").mkdir(exist_ok=True)
(ROOT / "docs/queue.json").write_text(json.dumps(queue, separators=(",", ":")))
print(len(queue), "queue items:", sum(q["source"] == "feed" for q in queue), "from the feed,",
      sum(q["source"] == "photo" for q in queue), "from photos")
