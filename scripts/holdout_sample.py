"""A fresh sample for testing the rules: 50 products the better rules flag, none of them in the first
100 (which the rules were tuned on). Writes data/review/holdout_sample.jsonl."""
import json
import random
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from desk.rules import declared  # noqa: E402


def text(v):
    try:
        return " ".join(e["text"] or "" for e in v).strip()
    except TypeError:
        return ""


seen = {json.loads(line)["gtin"] for line in (ROOT / "data/review/allergen_sample.jsonl").open()}
df = duckdb.connect().sql(f"""select gtin, short_description, ingredients, ingredients_text, allergens_tags, traces_tags
  from '{ROOT / "data/work/pairs.parquet"}' where off_from_usda = false""").df()
flagged = []
for r in df.itertuples():
    lt = text(r.ingredients_text)
    if not lt or r.gtin in seen:
        continue
    tags = {s.split(":", 1)[1] for s in (list(r.allergens_tags) if r.allergens_tags is not None else [])}
    gap = {a: w for a, w in declared(r.ingredients).items() if a not in tags}
    if gap:
        flagged.append({"gtin": r.gtin, "product": r.short_description, "flagged": gap, "listing_tags": sorted(tags),
                        "supplier_ingredients": r.ingredients, "listing_ingredients": lt})
print(len(flagged), "flagged by the better rules, outside the first sample")
random.Random(7).shuffle(flagged)
with (ROOT / "data/review/holdout_sample.jsonl").open("w") as f:
    for row in flagged[:50]:
        f.write(json.dumps(row) + "\n")
