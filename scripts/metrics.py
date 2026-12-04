"""Every number the diagnostic quotes, computed from the prepared tables (run scripts/prepare.py first).

Writes data/metrics.json and prints it. Run: .venv/bin/python scripts/metrics.py
"""
import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "data" / "work"
c = duckdb.connect()
c.sql(f"create view pairs as select * from '{WORK / 'pairs.parquet'}'")
c.sql("create view p as select * from pairs where off_from_usda = false")  # independent listings only


def one(sql):
    return c.sql(sql).fetchall()[0][0]


def pct(num, den):
    return round(100 * num / den, 1) if den else None


m = {}
m["usda_products"] = one(f"select count(*) from '{WORK / 'usda_latest.parquet'}'")
m["off_us_products"] = one(f"select count(*) from '{WORK / 'off_us.parquet'}'")
m["matched"] = one("select count(*) from pairs")
m["matched_copied_from_usda"] = one("select count(*) from pairs where off_from_usda")
n = m["independent"] = one("select count(*) from p")

has = {
    "ingredients": "ingredients_text is not null and len(ingredients_text) > 0",
    "category": "categories_tags is not null and len(categories_tags) > 0",
    "quantity": "quantity is not null and quantity <> ''",
    "brand": "brands is not null and brands <> ''",
    "product_name": "product_name is not null and len(product_name) > 0",
}
supplier_has = {
    "ingredients": "ingredients is not null and ingredients <> ''",
    "category": "branded_food_category is not null and branded_food_category <> ''",
    "quantity": "(package_weight is not null and package_weight <> '') or (serving_size is not null and serving_size <> '')",
    "brand": "coalesce(brand_name, brand_owner, '') <> ''",
    "product_name": "coalesce(short_description, '') <> '' or coalesce(brand_name, '') <> ''",
}
m["fields"] = {}
for f, cond in has.items():
    missing = one(f"select count(*) from p where not coalesce({cond}, false)")
    missing_but_supplier_has = one(
        f"select count(*) from p where not coalesce({cond}, false) and coalesce({supplier_has[f]}, false)")
    m["fields"][f] = {
        "listing_missing": missing, "listing_missing_pct": pct(missing, n),
        "supplier_has_pct": pct(one(f"select count(*) from p where coalesce({supplier_has[f]}, false)"), n),
        "missing_but_supplier_has": missing_but_supplier_has,
        "missing_but_supplier_has_pct": pct(missing_but_supplier_has, n),
    }

m["supplier_changed_after_listing_edit"] = one(
    "select count(*) from p where try_cast(modified_date as date) > to_timestamp(last_modified_t)::date")
m["supplier_changed_after_listing_edit_pct"] = pct(m["supplier_changed_after_listing_edit"], n)
m["supplier_versions_gt1_pct"] = pct(one("select count(*) from p where versions::int > 1"), n)
m["supplier_versions_median"] = one("select median(versions::int) from p")
m["listing_quality_error_pct"] = pct(
    one("select count(*) from p where data_quality_errors_tags is not null and len(data_quality_errors_tags) > 0"), n)
m["supplier_categories"] = one("select count(distinct branded_food_category) from p")
m["listing_categories"] = one("select count(distinct s) from (select unnest(categories_tags) s from p)")
m["supplier_source_split"] = dict(c.sql("select data_source, count(*) from p group by 1 order by 2 desc").fetchall())

# Listings with no supplier record at all: label photos are their only source.
c.sql(f"create view nofeed as select * from '{WORK / 'off_us.parquet'}' o where not exists "
      f"(select 1 from '{WORK / 'usda_latest.parquet'}' u where u.gtin = o.gtin)")
m["no_supplier_record"] = one("select count(*) from nofeed")
m["no_supplier_record_pct"] = pct(m["no_supplier_record"], m["off_us_products"])
m["no_supplier_record_no_ingredients"] = one(
    "select count(*) from nofeed where list_contains(states_tags, 'en:ingredients-to-be-completed')")
m["no_supplier_record_no_ingredients_with_photos"] = one(
    "select count(*) from nofeed where list_contains(states_tags, 'en:ingredients-to-be-completed') and coalesce(max_imgid, 0)::int > 0")

# Allergens: the keyword screen, then the hand-checked sample of 100.
review = ROOT / "data" / "review"
both = one("select count(*) from p where ingredients_text is not null and len(ingredients_text) > 0")
flagged = sum(1 for _ in (review / "allergen_sample_all_flagged.txt").open())
verdicts = [json.loads(line) for line in (review / "allergen_sample_verdicts.jsonl").open()]
real = sum(v["verdict"].startswith("listing") for v in verdicts)
tag_missing = sum(v["verdict"] == "listing text has it, tag missing" for v in verdicts)
text_missing = sum(v["verdict"] == "listing text lacks it" for v in verdicts)
p_real = real / len(verdicts)
se = (p_real * (1 - p_real) / len(verdicts)) ** 0.5
m["allergen"] = {
    "pairs_both_have_ingredients": both,
    "keyword_flagged": flagged, "keyword_flagged_pct": pct(flagged, both),
    "sample": len(verdicts), "sample_real": real, "sample_tag_missing": tag_missing,
    "sample_text_missing": text_missing,
    "sample_false_alarm": sum(v["verdict"] == "keyword false positive" for v in verdicts),
    "sample_unclear": sum(v["verdict"] == "unclear" for v in verdicts),
    "estimated_real_products": round(flagged * p_real),
    "estimated_real_pct": pct(flagged * p_real, both),
    "estimated_real_pct_low": pct(flagged * max(0, p_real - 1.96 * se), both),
    "estimated_real_pct_high": pct(flagged * (p_real + 1.96 * se), both),
}

# The better rules (desk/rules.py), tested on 50 fresh products they were not tuned on.
hold = [json.loads(line) for line in (review / "holdout_verdicts.jsonl").open()]
hold_real = sum(v["verdict"].startswith("listing") for v in hold)
ph = hold_real / len(hold)
seh = (ph * (1 - ph) / len(hold)) ** 0.5
m["rules"] = {
    "holdout": len(hold), "holdout_real": hold_real,
    "holdout_false_alarm": sum(v["verdict"] == "keyword false positive" for v in hold),
    "holdout_unclear": sum(v["verdict"] == "unclear" for v in hold),
    "holdout_precision_pct": pct(hold_real, len(hold)),
    "holdout_precision_low_pct": round(100 * max(0, ph - 1.96 * seh), 1),
    "holdout_precision_high_pct": round(100 * min(1, ph + 1.96 * seh), 1),
}

out = ROOT / "data" / "metrics.json"
out.write_text(json.dumps(m, indent=2))
print(json.dumps(m, indent=2))
