"""Test the label reader on photos whose ingredient list was marked by hand.

Test set: Open Food Facts ingredient-detection, test split (CC BY-SA 4.0). Each row has a label
photo and the ingredient list marked in the label's text by a person. This script keeps English
lists only (the store is in the US), reads each photo with desk/label_reader.py, and scores:

- word overlap with the hand-marked list (F1 over words, after lowercasing and dropping punctuation);
- allergens: the rules file run on both texts. A reading that drops an allergen the marked list has
  is the failure that matters.

The marked list comes from machine-read label text, so it has its own misreadings; low scores are
checked by hand before they count against the model.

Usage:
  .venv/bin/python scripts/eval_labels.py --n 20            # paid: one call per photo
  .venv/bin/python scripts/eval_labels.py --n 20 --dry-run  # list the photos, no calls
"""
import argparse
import ast
import gzip
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from desk.rules import declared  # noqa: E402

SRC = ROOT / "data/raw/ingredient-detection/ingredient_detection_dataset_test.jsonl.gz"
OUT = ROOT / "data/review/label_eval.jsonl"
ENGLISH = re.compile(r"\b(sugar|salt|water|oil|flour|natural|flavor|acid|milk|corn|syrup|contains|less than)\b", re.I)
NOT_ENGLISH = re.compile(r"\b(de|en|et|und|con|del|des|suiker|zout|farinha|azucar|azúcar|sucre|zucker|zucchero|sel|sal|aceite|huile|leite|lait|eau|wasser|agua|água|acqua|met|van|ou|y|e|z|i|woda|cukier)\b", re.I)


def parse(v):
    return ast.literal_eval(v) if isinstance(v, str) else v


def gold_text(row):
    return " ".join(row["text"][a:b] for a, b in parse(row["offsets"])).strip()


def image_url(meta):
    return meta["url"].replace("static.openfoodfacts.org", "images.openfoodfacts.org").replace(".json", ".jpg")


PHOTOS = ROOT / "data/raw/label_photos"


def local_photo(url, meta):
    """A local copy of the photo (git-ignored), fetched once, so the API never has to download it."""
    import time
    import urllib.request
    PHOTOS.mkdir(parents=True, exist_ok=True)
    path = PHOTOS / f"{meta['barcode']}_{meta['image_id']}.jpg"
    if not path.exists():
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "product-content-desk research script"})
                path.write_bytes(urllib.request.urlopen(req, timeout=60).read())
                break
            except OSError:
                time.sleep(3 * (attempt + 1))
    return str(path) if path.exists() else None


def words(t):
    return re.findall(r"[a-z0-9]+", (t or "").lower())


def f1(pred, gold):
    from collections import Counter
    p, g = Counter(words(pred)), Counter(words(gold))
    common = sum((p & g).values())
    if not common:
        return 0.0
    precision, recall = common / sum(p.values()), common / sum(g.values())
    return 2 * precision * recall / (precision + recall)


def sample(n, seed=11):
    rows = [json.loads(line) for line in gzip.open(SRC, "rt")]
    english = [r for r in rows if len(ENGLISH.findall(gold_text(r))) >= 3 and len(NOT_ENGLISH.findall(gold_text(r))) <= 1]
    random.Random(seed).shuffle(english)
    return english[:n], len(rows), len(english)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--effort", default="medium")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--only-missing", action="store_true", help="read only photos not already in --out, and append")
    args = ap.parse_args()

    picked, total, english = sample(args.n)
    print(f"test split: {total} photos, {english} with an English ingredient list; using {len(picked)}")
    if args.dry_run:
        for r in picked:
            print(" ", image_url(parse(r["meta"])), "|", gold_text(r)[:80])
        return

    env = ROOT / ".env"  # ANTHROPIC_API_KEY=..., kept out of git
    if env.exists():
        import os
        for line in env.read_text().splitlines():
            k, _, v = line.partition("=")
            if k.strip() and v.strip():
                os.environ.setdefault(k.strip(), v.strip())
    import anthropic
    from desk.label_reader import read_label
    client = anthropic.Anthropic()
    results, cost = [], 0.0
    out = Path(args.out)
    done = set()
    if args.only_missing and out.exists():
        done = {json.loads(line)["barcode"] for line in out.open()}
    with out.open("a" if args.only_missing else "w") as f:
        for r in picked:
            meta, gold = parse(r["meta"]), gold_text(r)
            if meta["barcode"] in done:
                continue
            url = image_url(meta)
            try:
                reading = read_label(url, client=client, model=args.model, effort=args.effort,
                                     image_path=local_photo(url, meta))
            except anthropic.BadRequestError as e:  # for example an image the API cannot fetch
                print("  skipped", meta["barcode"], e.message[:100])
                continue
            g_all, p_all = declared(gold), declared(reading.ingredients)
            row = {"barcode": meta["barcode"], "image": url, "gold": gold, "read": reading.ingredients,
                   "complete": reading.complete, "note": reading.note, "model": reading.model,
                   "f1": round(f1(reading.ingredients, gold), 3),
                   "allergens_gold": sorted(g_all), "allergens_read": sorted(p_all),
                   "allergens_dropped": sorted(set(g_all) - set(p_all)),
                   "allergens_added": sorted(set(p_all) - set(g_all)),
                   "input_tokens": reading.input_tokens, "output_tokens": reading.output_tokens,
                   "cost_usd": round(reading.cost_usd, 5), "stop_reason": reading.stop_reason}
            f.write(json.dumps(row) + "\n")
            results.append(row)
            cost += reading.cost_usd
            print(f"  {meta['barcode']}  f1 {row['f1']:.2f}  dropped {row['allergens_dropped'] or '-'}  "
                  f"added {row['allergens_added'] or '-'}  ${reading.cost_usd:.4f}")
    if not results:
        return
    n = len(results)
    print(f"\n{n} photos read with {args.model} (effort {args.effort}), total ${cost:.3f}, ${cost / n:.4f} each")
    print(f"median word F1: {sorted(r['f1'] for r in results)[n // 2]:.2f}")
    print(f"photos where an allergen in the marked list was dropped: {sum(1 for r in results if r['allergens_dropped'])}")
    print(f"photos where the reading has an allergen the marked list lacks: {sum(1 for r in results if r['allergens_added'])}")
    print(f"marked incomplete by the model: {sum(1 for r in results if not r['complete'])}")
    print(f"written to {out}")


if __name__ == "__main__":
    main()
