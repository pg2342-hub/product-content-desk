"""Draw a fixed sample of 100 products where the supplier's ingredients name a major allergen that
the listing does not tag, and write each one out for review (data/review/allergen_sample.jsonl)."""
import json
import re
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
A = {"milk": r"\b(milk|cream|butter|whey|casein|cheese|lactose|yogurt)\b", "eggs": r"\beggs?\b|\balbumin\b",
     "fish": r"\b(fish|anchov|tuna|salmon|cod|pollock)", "crustaceans": r"\b(shrimp|crab|lobster|crayfish|prawn)",
     "nuts": r"\b(almond|cashew|pecan|walnut|hazelnut|pistachio|macadamia|brazil nut)", "peanuts": r"\bpeanut",
     "gluten": r"\b(wheat|barley|rye|spelt|malt)\b", "soybeans": r"\bsoy|soya|soybean", "sesame-seeds": r"\bsesame"}


def found(t):
    t = t.lower() if isinstance(t, str) else ""
    return {k: m.group(0) for k, p in A.items() if (m := re.search(p, t))}


def text(v):
    try:
        return " ".join(e["text"] or "" for e in v).strip()
    except TypeError:
        return ""


df = duckdb.connect().sql(f"""select gtin, brand_owner, short_description, branded_food_category, ingredients,
  ingredients_text, allergens_tags, traces_tags, modified_date, last_modified_t
  from '{ROOT / "data/work/pairs.parquet"}' where off_from_usda = false""").df()
rows = []
for r in df.itertuples():
    lt = text(r.ingredients_text)
    if not lt:
        continue
    tags = {s.split(":", 1)[1] for s in (list(r.allergens_tags) if r.allergens_tags is not None else [])}
    missing = {k: w for k, w in found(r.ingredients).items() if k not in tags}
    if missing:
        rows.append((r, lt, tags, missing))
import random  # noqa: E402
(ROOT / "data/review/allergen_sample_all_flagged.txt").write_text("".join(r.gtin + "\n" for r, *_ in rows))
random.Random(20261204).shuffle(rows)
out = ROOT / "data/review/allergen_sample.jsonl"
with out.open("w") as f:
    for r, lt, tags, missing in rows[:100]:
        f.write(json.dumps({"gtin": r.gtin, "product": r.short_description, "category": r.branded_food_category,
            "missing": missing, "listing_tags": sorted(tags),
            "listing_traces": sorted(list(r.traces_tags) if r.traces_tags is not None else []),
            "supplier_ingredients": r.ingredients, "listing_ingredients": lt,
            "supplier_modified": r.modified_date}) + "\n")
print(len(rows), "flagged;", "wrote 100 to", out)
