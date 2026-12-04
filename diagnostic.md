# Product content desk: diagnostic

**Setting.** A grocery retailer's product content desk: the team that turns supplier data into the product pages shoppers read. The question is where AI actually pays off on that desk, and where it doesn't.

**Data.** No retailer's internal data is used. Two public sources stand in for the two sides of the desk, joined on the product barcode:

- **Before, the supplier feed:** USDA FoodData Central, Branded Foods (October 2026 release). These are labels that brand owners submit through the industry's data networks (Label Insight and GDSN): 443,254 products.
- **After, the listing:** Open Food Facts, products sold in the United States: 959,761 products.

363,590 products appear in both. For 298,137 of them, Open Food Facts imported USDA data at some point, so the listing is partly a copy of the feed. Those are left out. **The 63,934 that remain are independent listings, built from shopper scans and label photos.** Every number below is about those, unless it says otherwise.

Open Food Facts is a crowd-built catalogue, not a retailer's. It is a fair stand-in for a listing that drifts away from its source, but its gaps are larger than a well-run desk's. Read the rates as the shape of the problem, not a benchmark.

## Summary

1. **The data exists upstream but never reaches the page.** The supplier sent ingredients for 100% of these products. 71.3% of the listings have none. The same holds for category (73.2% missing) and quantity (71.7%).
2. **Listings go stale.** For 21.7% of products, the supplier changed the record after the listing was last edited. Supplier records change about once every two years per product (0.54 changes a year).
3. **About 7% of listings show incomplete allergen information.** Where both sides have ingredients, an estimated 7.4% of listings miss a major allergen that the supplier's ingredients declare (likely range 5.8% to 8.9%).
4. **A naive keyword rule cannot run that check, but a careful one mostly can.**
   - A naive rule flags 15.7% of products, and half of those flags are false: cocoa butter, cream of tartar, almond milk, refined soybean oil.
   - A rules file that knows those look-alikes is right on 92% of its flags, tested on products it was not written against.
   - What is left is a long tail: "cheese alternative", "sunflower milk", garbled photo text.
5. **Most of the fix is not AI.** For products in the supplier feed, copying fields across, re-checking when the feed changes, and screening for allergens are all rules. AI earns its place in narrower jobs: the long tail the rules miss, a reason a reviewer can check in seconds, and mapping categories once. Its biggest job is outside the feed: reading label photos for the 62% of US listings that have no supplier record. On 107 test labels the cheapest Claude model lost no allergen, at under a tenth of a cent a photo.

**Recommendation: deliver two things first.** Sync from the feed, then an allergen review queue: rules flag, AI explains and catches the long tail, a person approves. Everything else waits.

## Findings

### 1. The supplier's data does not reach the listing

| Field | Listing missing it | Supplier has it |
|---|---|---|
| Ingredients | 71.3% | 100% |
| Category | 73.2% | 100% |
| Quantity | 71.7% | 99.4% |
| Brand | 38.0% | 100% |
| Product name | 0.7% | 94.1% |

The listing almost always has a name, because a shopper or scanner needs one to create it. Nearly everything past the name is missing, though the supplier sent it. This is a data-flow problem. Nothing has to be inferred; it has to be carried across.

### 2. Listings go stale

- 73.4% of products have more than one supplier record. The median is 3.
- Across the feed, records change 0.54 times per product per year. USDA publishes in batches, so treat this as an average, not a schedule.
- For 21.7% of products (13,851), the latest supplier record is newer than the listing's last edit. Some of those changes will be cosmetic, others are reformulations. Nobody is told which.

### 3. Allergen gaps, measured carefully

Where both sides have ingredients (18,351 products), I compared the nine major US allergens: milk, eggs, fish, crustacean shellfish, tree nuts, peanuts, wheat, soy and sesame.

- **The keyword screen** flags 2,878 products (15.7%) where the supplier's ingredients name an allergen that the listing doesn't tag.
- **A hand check of 100 of them, drawn at random,** found:
  - **50 false alarms.** Cocoa butter, cream of tartar, coconut and almond "milk", peanut butter read as butter. Also highly refined soybean oil and barley malt, which US labelling rules leave out of the major allergens.
  - **19 real: the tag is missing.** The listing's own ingredients name the allergen, but its allergen field doesn't. Examples: albacore tuna with no fish tag, and "contains: wheat and sesame" with no sesame tag.
  - **28 real: the listing's ingredients are incomplete.** The supplier lists eggs, wheat, cheese or soy, and the listing's ingredient text doesn't. Usually it was read partially or wrongly from a photo, or it predates the current recipe.
  - **3 unclear:** macadamia oil, glucose syrup made from wheat, and wheatgrass juice.
- **Estimate:** 47 of 100 flags are real, so about 1,353 products, or **7.4% of listings with ingredients** (likely 5.8% to 8.9%).
- **My own first pass got 3 of the 100 wrong.** I judged each product by the first matching word. Two had soy lecithin further down the list, and one had wheatgrass. That is the mistake a hurried reviewer makes, and it's why every mention has to be checked, not the first.

Two failure types, two fixes. A missing tag is a reading problem: something has to understand the ingredient list. Incomplete text is a data-flow problem: the supplier's ingredients should replace it. Both end with a person approving, because this is a safety field.

### 4. Rules do most of the screening; AI does the rest

**A naive rule fails.** A rule that matches "butter" or "milk" cannot tell cocoa butter from butter, or oat milk from milk. Half of its flags were false. A reviewer facing a queue that is wrong half the time stops reading it.

**A careful rules file mostly succeeds.** It knows the look-alikes: cocoa butter, cream of tartar, plant milks, nut butters, refined oils, "free" claims, and trace statements. I wrote it against the first 100 products and tested it on 50 it had never seen:

- **46 of the 50 flags were real**, which is 92% (likely 84% to 99%).
- **The 4 misses** were "coconut-milk" with a hyphen, "cheese alternative", "sunflower milk", and a "natural butter flavor" that may or may not be dairy.

So screening is a rules job, and the rules file is something the food safety lead can read and own. AI earns its place in three narrower jobs:

1. **The long tail the rules can't list in advance:** new look-alikes like "cheese alternative", and messier inputs than this feed has: garbled photo text such as "soy lectellin", and other languages.
2. **The reason.** Each flag needs a sentence a reviewer can check in seconds: what the supplier says, what the listing says, and which of the two failure types this is.
3. **Telling a missing tag from a stale recipe,** which needs the dates and both texts read together.

**What do the rules miss?** Among the 16,787 products the rules don't flag, I searched for rarer words that declare an allergen: miso, tamari, kefir, bulgur, "tree nuts", shellfish, and others. 19 products had one that the listing doesn't tag. On inspection, almost none are real gaps:

- chickpea and rice miso, which contain no soy;
- water kefir, which is not dairy;
- "tree nut-free" claims and facility statements;
- "contains tree nuts: coconut", where coconut is not treated as a tree nut.

This is a check of vocabulary, not a full measure of recall, but it points one way. **In a clean supplier feed, a careful rules file misses very little.** The model is worth running for the reasons and for messier inputs, not to find more allergens in typed ingredient lists.

### 4b. The model's reasons, measured

For each flag, Claude Haiku 5.5 says which case it is (tag missing, listing text incomplete, false alarm) and writes one sentence for the reviewer. I scored its calls against my hand checks of 146 flags; the 4 I marked unclear are left out.

- **First prompt:** it agreed on 123 of 146, but called 3 real gaps false alarms. The causes:
  - it thought lactose doesn't declare milk;
  - it thought soy lecithin is exempt;
  - it dismissed two products where the supplier and the listing describe different products.
- **Revised prompt:**
  - **What changed:** it states the lactose and lecithin facts, adds a "different product" case, and says to never dismiss when unsure.
  - **Real gaps dismissed:** 1. Agreement fell to 116 of 146, because it now sends more false alarms to the reviewer, which is the right trade for a safety field.
  - **Caveat:** it was revised after seeing these products, so its numbers are optimistic.
- **A new finding: one barcode, two products.** On 11 flags the model said the supplier and the listing describe different products. I checked them: about 7 really are (a pizza against a peanut butter bread, a meat sauce against "rice, sugar, and salt"); the rest are variety packs, or a listing that captured the nutrition panel. A barcode attached to the wrong record needs fixing before any allergen question makes sense.
- **Cost:** under 4 hundredths of a cent per flag ($0.05 for 150).

The model never decides alone. A reviewer sees its case and reason, and dismisses or approves.

### 5. Categories do not line up

The supplier uses 218 categories. The listings use 3,364 distinct category tags. Mapping one system to the other is fuzzy, and many-to-many. But it is a property of the category pair, not of each product. So map the categories once: AI suggests a mapping for each of the 218, a person confirms it, and from then on it is a lookup table.

### 6. Reading label photos works, and the cheapest model is enough

For products with no supplier record, the label photo is the only source. I tested two Claude models on all 107 English label photos in Open Food Facts' ingredient-detection test set, where a person had marked the ingredient list in the label's text. The models were told to:
- copy the list exactly,
- write [illegible] rather than guess,
- flag anything cut off or hidden.

| | Claude Opus 5.5 | Claude Haiku 5.5 |
|---|---|---|
| Allergens lost against the marked list | 0 real (1 apparent, explained below) | 0 real (the same 1) |
| Allergens the reading adds | 7, all correct | the same 7 |
| Median word overlap with the marked list | 0.92 | 0.92 |
| Lists the model flagged as partly unreadable | 14 | 16 |
| Cost per photo | 2.7 cents | 0.08 cents |
| Cost for all 107 | $2.90 | $0.09 |

- **The one apparent loss is an error in the marked list.** A fold on the label hid part of "soybean oil", and the marked text reads "SOYBEAN OSALT". Both models read "soybean oil", marked the fold as illegible, and flagged the list as incomplete. Refined soybean oil is not a major allergen, so nothing was lost.
- **The 7 additions are allergen statements printed on the label** that the marked list left out: "Contains: wheat & soy", "Allergy advice: contains soy and milk", "If seeded, sesame seeds added", and "milk protein, lactose (milk)" in a list the marking cut short.
- **Low word scores mostly come from the marked list:** misread words ("Bye flour" for rye), other languages mixed in, or sub-ingredient breakdowns it skipped.
- **The test found gaps in my rules file, not in the models.** It treated "may be present", "made on equipment that processes" and "trace amounts of" as ingredients, and missed "butterfat". All four are fixed. The rules still keep every real gap in the earlier hand-checked samples.

**Use the cheaper model.** On these 107 labels Haiku matched Opus on every allergen, for about 3% of the cost. At 0.08 cents a photo, reading 300,000 labels costs about $260. The reason to pay more would be harder labels than these, and the review queue will show that: track how often reviewers correct Haiku's readings.

## Opportunities

| # | Opportunity | Verdict | Value | Effort | Risk |
|---|---|---|---|---|---|
| 1 | Fill empty listing fields from the feed (ingredients, quantity, brand) | Plain rules | High: about 7 in 10 listings | Low | Low, once allergens pass through #3 |
| 2 | Watch the feed and re-queue a listing when its supplier record changes | Plain rules | Medium: 21.7% stale today | Low | Low |
| 3 | Allergen review queue: rules flag, AI explains and catches the long tail, a person approves | Rules first, AI second, a person decides | High: about 7% of listings, and a safety field | Medium | Contained: nothing changes without approval |
| 4 | Map supplier categories to the store's categories | AI once, then a table | Medium | Low | Low |
| 5 | Check nutrition arithmetic (stated calories against the nutrients) | Plain rules | Low: 5.8% of listings have an error, mostly calories | Low | Low |
| 6 | Read ingredients from label photos, for products with no supplier record | AI (the cheapest model), with a person approving allergens | High where it applies: 62% of US listings have no supplier record. No allergen lost on 107 test photos | Medium | Medium: photos can be partial or blurred; the model flags it |

**Deliver first: #1 with #2, then #3.** Sync closes most gaps, but it pours supplier ingredients into listings that a person has never checked. So the allergen queue has to ship with it. Together they make the content desk trustworthy, then complete. #4 is a one-week job that can follow.

**#6 is the next real AI project, and it depends on how a store's catalogue splits.** For products in the supplier feed, photos add little. But 596,171 of the 959,761 US listings (62%) have no supplier record at all. 491,918 of those have no ingredients, and 314,396 have label photos. Open Food Facts lists far more small brands and imports than a typical supermarket stocks, so a real store's share will be lower. Measuring it is the first question to ask the client.

## Money, with every assumption stated

**The labour case is modest.**

- Assume a store carries 30,000 food products (an assumption; typical for a US supermarket).
- At the measured 0.54 supplier changes per product per year, that is about 16,200 listing updates a year.
- At 10 minutes per update (a mid-range vendor benchmark of 6 to 16, treated as an assumption), that is about 2,700 hours a year, or one and a half people.

Sync removes most of that, but it is not the reason to do this.

**The real case is risk and completeness.**

- At 7.4%, a 30,000-product catalogue has around 2,200 listings with incomplete allergen information.
- Undeclared allergens are one of the most common causes of food recalls in the US.
- Returns and lost sales from missing or wrong product information are a recurring finding in retail surveys. Those figures come from vendors, so this memo does not lean on them.

The honest pitch: the labour saving pays for the work, and the allergen queue is why it can't wait.

## What a person still owns

- Approving every allergen change before it reaches a shopper.
- Approving the 218 category mappings once, and any new supplier category after that.
- Deciding which kinds of supplier change matter enough to re-review: recipe and allergens always, packaging photos never.

## Open questions for a real engagement

1. How many listings does the desk change a week today, and how long does each take? That replaces the 10-minute assumption.
2. Which supplier networks feed this store, and how often do they deliver? That sets how fresh sync can be.
3. Who signs off on allergen information today, and is it written down? The queue should match the existing process, not invent a new one.

## Method

- **Data:** USDA FoodData Central Branded Foods (public domain, released October 29, 2026). Open Food Facts food products (ODbL), read December 4, 2026.
- **Join:** barcodes reduced to digits and padded to 14 (GTIN-14). The latest supplier record per barcode. Open Food Facts listings tagged with a USDA data source were excluded.
- **Allergen screen:** keyword match on the supplier's ingredients for the nine major US allergens, compared with the listing's allergen tags.
- **Hand check:** a random sample of 100 flagged products, fixed seed. Each verdict is recorded with its reason in `data/review/allergen_sample_verdicts.jsonl`, and the three I corrected on a second look are marked. The range is a 95% normal interval.
- **Label photos:** `desk/label_reader.py` and `scripts/eval_labels.py`, on the Open Food Facts ingredient-detection test split (CC BY-SA 4.0). Every reading is in `data/review/label_eval_opus.jsonl` and `label_eval_haiku.jsonl`; `scripts/compare_labels.py` rescores them with the current rules.
- **Rules test:** `desk/rules.py`, written against those 100, then tested on 50 different products it flagged (`data/review/holdout_verdicts.jsonl`). The rules were not changed after seeing the 50.
- **Reproduce:** `scripts/prepare.py`, `scripts/allergen_sample.py`, `scripts/holdout_sample.py`, then `scripts/metrics.py`. Every number here is in `data/metrics.json`.
