"""Rescore the saved label readings with the current rules and compare models on the photos both read.
Run: .venv/bin/python scripts/compare_labels.py"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from desk.rules import declared  # noqa: E402
from eval_labels import f1  # noqa: E402

runs = {m: {r["barcode"]: r for r in map(json.loads, (ROOT / f"data/review/label_eval_{m}.jsonl").open())}
        for m in ("opus", "haiku")}
both = sorted(set(runs["opus"]) & set(runs["haiku"]))
summary = {"photos_both_read": len(both)}
for m, rows in runs.items():
    drop, add, scores, cost, incomplete = [], [], [], 0.0, 0
    for b in both:
        r = rows[b]
        g, p = set(declared(r["gold"])), set(declared(r["read"]))
        if g - p:
            drop.append((b, sorted(g - p)))
        if p - g:
            add.append((b, sorted(p - g)))
        scores.append(f1(r["read"], r["gold"]))
        cost += r["cost_usd"]
        incomplete += not r["complete"]
    scores.sort()
    summary[m] = {"median_f1": round(scores[len(scores) // 2], 2), "f1_below_0_8": sum(s < 0.8 for s in scores),
                  "allergen_dropped": drop, "allergen_added": add, "marked_incomplete": incomplete,
                  "cost_usd": round(cost, 3), "cost_per_photo": round(cost / len(both), 4)}
(ROOT / "data/review/label_compare.json").write_text(json.dumps(summary, indent=1))
print(json.dumps(summary, indent=1))
