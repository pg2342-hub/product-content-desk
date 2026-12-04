"""Build the matched before-and-after table for the product content desk.

Before: USDA FoodData Central, Branded Foods (the supplier feed: GDSN and Label Insight records).
After:  Open Food Facts, products sold in the United States (a public listing for the same barcode).

Both sides are keyed on the barcode, normalised to 14 digits (GTIN-14). Open Food Facts products
that were imported from USDA data are marked, so a copy is never counted as an independent listing.

Writes data/work/usda_latest.parquet, data/work/off_us.parquet and data/work/pairs.parquet, then
prints a profile. Run: .venv/bin/python scripts/prepare.py
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
WORK = ROOT / "data" / "work"
WORK.mkdir(parents=True, exist_ok=True)
USDA = RAW / "FoodData_Central_branded_food_csv_2026-10-29" / "branded_food.csv"
OFF = RAW / "off_food.parquet"

c = duckdb.connect()
# A barcode is digits only, left-padded to 14; anything shorter than 8 digits is not a GTIN.
c.sql("""create macro gtin14(x) as case
  when length(regexp_replace(coalesce(x,''), '[^0-9]', '', 'g')) between 8 and 14
  then lpad(regexp_replace(x, '[^0-9]', '', 'g'), 14, '0') end""")

# Before: the latest record per barcode, plus how many versions the supplier sent.
c.sql(f"""
copy (
  with b as (select *, gtin14(gtin_upc) g from read_csv('{USDA}', all_varchar=true)),
  ranked as (
    select *, row_number() over (partition by g order by modified_date desc nulls last, fdc_id desc) rn,
           count(*) over (partition by g) versions
    from b where g is not null)
  select g as gtin, fdc_id, brand_owner, brand_name, short_description, ingredients,
         serving_size, serving_size_unit, household_serving_fulltext, package_weight,
         branded_food_category, data_source, modified_date, discontinued_date, versions
  from ranked where rn = 1
) to '{WORK / "usda_latest.parquet"}' (format parquet)""")

# After: US products only, with the columns the diagnostic uses.
c.sql(f"""
copy (
  select gtin14(code) as gtin, code, brands, product_name, categories_tags, quantity, serving_size,
         ingredients_text, allergens_tags, traces_tags, labels_tags, states_tags, completeness,
         data_quality_errors_tags, data_quality_warnings_tags, data_sources_tags, owner, rev,
         created_t, last_modified_t, unique_scans_n, max_imgid, obsolete
  from read_parquet('{OFF}')
  where list_contains(countries_tags, 'en:united-states') and gtin14(code) is not null
) to '{WORK / "off_us.parquet"}' (format parquet)""")

c.sql(f"""
copy (
  select u.*, o.* exclude (gtin),
    list_has_any(o.data_sources_tags, ['database-usda-ndb-import', 'database-usda-branded-foods',
      'usda-ndb-import']) or exists (select 1 from unnest(o.data_sources_tags) t(s) where s ilike '%usda%')
      as off_from_usda
  from '{WORK / "usda_latest.parquet"}' u join '{WORK / "off_us.parquet"}' o using (gtin)
) to '{WORK / "pairs.parquet"}' (format parquet)""")

q = lambda s: c.sql(s).fetchall()  # noqa: E731
print("USDA products (latest record per barcode):", q(f"select count(*) from '{WORK / 'usda_latest.parquet'}'")[0][0])
print("Open Food Facts US products:", q(f"select count(*) from '{WORK / 'off_us.parquet'}'")[0][0])
print("Matched on barcode:", q(f"select count(*) from '{WORK / 'pairs.parquet'}'")[0][0])
print("  of which Open Food Facts copied from USDA:", q(f"select count(*) from '{WORK / 'pairs.parquet'}' where off_from_usda")[0][0])
print("  independent listings:", q(f"select count(*) from '{WORK / 'pairs.parquet'}' where not off_from_usda")[0][0])
print("Top data sources on the Open Food Facts side:")
for s, n in q(f"select s, count(*) n from (select unnest(data_sources_tags) s from '{WORK / 'off_us.parquet'}') group by 1 order by 2 desc limit 12"):
    print(f"  {n:>8}  {s}")
