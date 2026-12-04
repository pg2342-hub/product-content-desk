# Product content desk

Where AI pays off on a grocery store's product content desk, and where it doesn't. A diagnostic on public data, a requirements brief for the first delivery, a review queue a person works through, and the rules and checks behind every number.

**Demo:** https://pranavgudise.dev/product-content-desk/ (the review queue, with 207 real items)

What it found, on 63,934 products where the supplier's record and a public listing were built separately:

- 71.3% of listings have no ingredients, though the supplier sent them for every product.
- About 7.4% show incomplete allergen information (hand check of 100 flags; likely 5.8% to 8.9%).
- A careful rules file, not AI, does the allergen screening: 46 of 50 flags real on products it was not written against.
- 62% of US listings have no supplier record at all. For those, Claude Haiku 5.5 reads the label photo: on 107 hand-marked test labels it lost no allergen, matching Claude Opus 5.5 at about 3% of the cost.

- [The diagnostic](docs/diagnostic.md): findings, the opportunity table, and what to deliver first.
- [The requirements brief](docs/brief.md): sync from the supplier feed, plus an allergen review queue.

## Data

- **Supplier feed:** [USDA FoodData Central, Branded Foods](https://fdc.nal.usda.gov/download-datasets), release 2026-10-29. Public domain (CC0); credit FoodData Central.
- **Listings:** [Open Food Facts](https://world.openfoodfacts.org/data), US food products, read 2026-12-04. Database under the [ODbL](https://opendatacommons.org/licenses/odbl/1-0/), contents under the DbCL. The review samples in `data/review/` and `docs/queue.json` are extracts of it and carry the same licence.
- **Label photos and marked ingredient lists:** Open Food Facts [ingredient-detection](https://huggingface.co/datasets/openfoodfacts/ingredient-detection) test split, CC BY-SA 4.0. Photos are linked, not copied.

The code is MIT licensed (LICENSE). No store's data is used: "the store" is a stand-in.

Neither raw file is in the repository: they are 3 GB and 7.75 GB.

## Reproduce

```
python3 -m venv .venv && .venv/bin/pip install duckdb pandas
# put the USDA branded CSV folder and Open Food Facts food.parquet in data/raw/ (see scripts/prepare.py)
.venv/bin/python scripts/prepare.py          # join on barcode, drop listings copied from USDA
.venv/bin/python scripts/allergen_sample.py  # the 100-product hand-check sample
.venv/bin/python scripts/holdout_sample.py   # 50 fresh products for testing the rules
.venv/bin/python scripts/eval_rules.py       # naive screen against the better rules
.venv/bin/python scripts/metrics.py          # every number in the diagnostic, to data/metrics.json
# the model steps need ANTHROPIC_API_KEY (in the environment or a git-ignored .env)
.venv/bin/python scripts/eval_labels.py --n 107 --model claude-haiku-5-5 --out data/review/label_eval_haiku.jsonl
.venv/bin/python scripts/compare_labels.py   # rescore the saved readings with the current rules
.venv/bin/python scripts/build_queue.py      # reasons for each flag (cached), then docs/queue.json
.venv/bin/python scripts/build_demo.py       # docs/index.html
```

`desk/rules.py` is the allergen rules file: what declares each of the nine major US allergens, and the look-alikes that don't.
