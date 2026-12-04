"""Score the rules on the hand-checked sample: of the 100 products the naive screen flagged, which
flags survive the better rules, against the hand verdicts."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from desk.rules import declared  # noqa: E402

sample = [json.loads(line) for line in (ROOT / "data/review/allergen_sample.jsonl").open()]
verdicts = [json.loads(line) for line in (ROOT / "data/review/allergen_sample_verdicts.jsonl").open()]
kept = {"real": 0, "false": 0, "unclear": 0}
dropped = {"real": [], "false": 0, "unclear": 0}
for s, v in zip(sample, verdicts):
    tags = set(s["listing_tags"])
    still = {a for a in declared(s["supplier_ingredients"]) if a not in tags}
    kind = "real" if v["verdict"].startswith("listing") else "unclear" if v["verdict"] == "unclear" else "false"
    if still:
        kept[kind] += 1
    elif kind == "real":
        dropped["real"].append((v["i"], s["missing"], s["supplier_ingredients"][:160]))
    else:
        dropped[kind] += 1
total_real = sum(1 for v in verdicts if v["verdict"].startswith("listing"))
flagged = sum(kept.values())
print(f"naive screen: 100 flags, {total_real} real ({total_real}% precision)")
print(f"better rules: {flagged} flags kept, {kept['real']} real "
      f"({round(100 * kept['real'] / flagged)}% precision), {kept['false']} false, {kept['unclear']} unclear")
print(f"real gaps the better rules lose: {len(dropped['real'])} of {total_real}")
for d in dropped["real"]:
    print("  ", d)
