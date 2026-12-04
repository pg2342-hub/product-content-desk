# Product content desk

Where AI pays off on a grocery retailer's product content desk, and where it doesn't. A diagnostic on public data, a requirements brief for the first delivery, and the rules and checks behind every number.

- [The diagnostic](docs/diagnostic.md): findings, the opportunity table, and what to deliver first.
- [The requirements brief](docs/brief.md): sync from the supplier feed, plus an allergen review queue.

## Data

- **Supplier feed:** [USDA FoodData Central, Branded Foods](https://fdc.nal.usda.gov/download-datasets), release 2026-10-29. Public domain (CC0); credit FoodData Central.
- **Listings:** [Open Food Facts](https://world.openfoodfacts.org/data), US food products, read 2026-12-04. Database under the [ODbL](https://opendatacommons.org/licenses/odbl/1-0/), contents under the DbCL. The review samples in `data/review/` are extracts of it and carry the same licence.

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
```

`desk/rules.py` is the allergen rules file: what declares each of the nine major US allergens, and the look-alikes that don't.
