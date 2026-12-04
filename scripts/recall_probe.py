"""What do the rules miss? Among products the rules don't flag, look for rarer words that declare an
allergen (miso, kefir, bulgur, "tree nuts" and so on) that the listing doesn't tag. Writes
data/review/recall_probe.json for inspection. A vocabulary check, not a full recall measurement."""
import json
import re
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from desk.rules import clean, declared  # noqa: E402

WIDE = {"soybeans": r"\b(tamari|shoyu|miso|natto|tempeh)\b", "milk": r"\b(milk solids|kefir|skyr|quark|paneer|dairy)\b",
        "gluten": r"\b(triticale|bulgur|kamut|seitan|einkorn|emmer|couscous)\b", "nuts": r"\b(tree nuts?|nuts)\b",
        "crustaceans": r"\b(shellfish|surimi|imitation crab)\b"}


def text(v):
    try:
        return " ".join(e["text"] or "" for e in v).strip()
    except TypeError:
        return ""


df = duckdb.connect().sql(f"""select gtin, short_description, ingredients, ingredients_text, allergens_tags
  from '{ROOT / "data/work/pairs.parquet"}' where off_from_usda = false""").df()
unflagged, out = 0, []
for r in df.itertuples():
    if not text(r.ingredients_text) or not isinstance(r.ingredients, str):
        continue
    tags = {s.split(":", 1)[1] for s in (list(r.allergens_tags) if r.allergens_tags is not None else [])}
    if any(a not in tags for a in declared(r.ingredients)):
        continue
    unflagged += 1
    c = clean(r.ingredients)
    gap = {a: m.group(0) for a, p in WIDE.items() if a not in tags and (m := re.search(p, c, re.I))}
    if gap:
        out.append({"gtin": r.gtin, "product": r.short_description, "missed": gap, "tags": sorted(tags),
                    "supplier": r.ingredients})
(ROOT / "data/review/recall_probe.json").write_text(json.dumps(out, indent=1))
print(f"{unflagged} products the rules don't flag; {len(out)} have a rarer allergen word the listing doesn't tag")
