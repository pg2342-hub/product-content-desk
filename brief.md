# Requirements brief: sync and allergen review

What the engineer builds first. It covers opportunities #1 to #3 in the diagnostic: fill listings from the supplier feed, watch the feed for changes, and send every allergen question to a person.

## Who uses it

- **Content desk reviewers** work the queue: a few hundred items a week at first.
- **The food safety lead** owns the allergen rules and signs off on how disagreements are handled.
- **Shoppers** never see the queue. They see a listing only after a reviewer approves it.

## What it does

1. **Sync.** For each listing, compare it with the latest supplier record for the same barcode. Where the listing field is empty, propose the supplier's value: ingredients, quantity, brand. Never overwrite a filled field silently.
2. **Watch.** When a new supplier record arrives, compare it with the one the listing was built from. Ingredient or allergen changes re-queue the listing. Packaging, serving-size wording and dates don't.
3. **Allergen review.** For each listing in the queue, read the supplier's ingredients and the listing's ingredients and allergen tags. For each of the nine major allergens, decide:
   - what the supplier declares,
   - what the listing's text says,
   - what the listing's tags say.

   Then propose one change, with a reason a reviewer can check in a few seconds.

   **Rules run first, the model second.** The rules file screens every listing; in the diagnostic it was right on 92% of its flags. The model reads only what the rules flag, plus a sample of what they don't. Its jobs:
   - catch the look-alikes and garbled text the rules miss,
   - write the reason,
   - tell a missing tag from incomplete or out-of-date text.

Nothing reaches a shopper without a person's approval. The system proposes; the reviewer approves, edits or rejects.

## Inputs

| From | Fields |
|---|---|
| Supplier feed | barcode, brand, product description, ingredients, category, record date |
| Listing | barcode, name, ingredients text, allergen tags, trace (may contain) tags, last edit date |

## Output, per listing

```json
{
  "barcode": "00012345678905",
  "allergens": [
    {
      "allergen": "milk",
      "supplier": "declares",
      "supplier_evidence": "NONFAT DRY MILK",
      "listing_text": "absent",
      "listing_tag": "absent",
      "status": "listing text incomplete",
      "proposed": "replace the listing's ingredients with the supplier's, and tag milk",
      "reason": "The supplier lists nonfat dry milk. The listing's ingredients stop after 'enriched flour' and look cut off."
    }
  ],
  "needs_review": true
}
```

- **The statuses, in order of severity:** listing text incomplete; tag missing; listing tags an allergen the supplier doesn't declare; unclear; consistent.
- **The evidence** must quote the supplier's own words, so the reviewer can see it without opening anything.

## Rules that are not the model's call

These live in a short file the food safety lead owns, not in the prompt:

- **Not milk:** cocoa butter, cream of tartar, coconut milk or cream, plant "milks" (oat, almond, cashew, soy), peanut and nut butters, and anything labelled non-dairy. *Almond* milk is still a tree nut, and *soy* milk is still soy.
- **Exempt:** highly refined oils (soybean, peanut), under US labelling rules.
- **Not one of the nine:** barley, rye, malt and oats. These are shown as a gluten note, not as an allergen.
- **Separate:** "may contain" and "made in a facility with" statements are trace warnings, not ingredients. They go in their own field.
- **Not a declaration:** "free" claims, such as "peanut-free". They are never read as one.

## Edge cases to handle

- **Garbled photo text** (for example "soy ecithin. ontains soy"): read it as best as possible, say it looks garbled, and propose the supplier's text instead.
- **Ingredients in another language** (for example "lecitina de soya"): treat them the same as English.
- **A newer supplier record than the listing:** say the listing may predate a recipe change, and show both dates.
- **No supplier record for the barcode:** nothing to compare. Send it to the reviewer as such, and never guess.

## How we know it works

The test set is built before the model is chosen:

- the 100 hand-checked products from the diagnostic,
- 100 more flagged products,
- 100 that the rules did not flag, to measure what they miss. This is the test that decides whether the model is worth running at all.

Each one is labelled by a person.

| Measure | Target | Why |
|---|---|---|
| Real gaps caught (recall) | 95% or more | A missed allergen is the failure that matters |
| Flags that are real (precision) | At least the rules' 92% | A naive keyword screen was at 47%. The model has to add recall and reasons without losing precision |
| Reviewer time per item | Under 30 seconds | The reason and evidence have to do the work |
| Proposed changes approved unedited | Tracked, no target yet | Shows where the reasons fall short |

**Cost check before any build.** Run one model on 20 products and multiply out. For scale: a support agent of similar length costs about $0.0004 per item on Claude Haiku and $0.009 on Claude Sonnet, measured in golive-gate's support example. So all 18,351 products with ingredients would cost roughly $7 to $165. Reading only what the rules flag (about 8% of them) cuts that by more than ten times.

## Rollout

1. **Weeks 1 and 2: build and shadow.**
   - Week 1: sync and the allergen checker on one category group, snacks, the largest in the data, on the test set.
   - Week 2: shadow mode. The queue is filled but changes nothing, and one reviewer marks each item right or wrong.
2. **Weeks 3 and 4: live, with approval.** The reviewer approves changes for snacks. Measure time per item and approval rate weekly.
3. **Expand** one category group at a time, while recall and precision hold on that group's sample.

**After the engagement**, the content desk lead owns the rules file and the test set. A 15-minute weekly review covers every item where the reviewer disagreed with the proposal; each one either becomes a rule, a test case, or a known limit.

## Out of scope for now

- Reading label photos (diagnostic #6).
- Category mapping (#4), which follows as its own short project.
- Nutrition arithmetic (#5), which is a rules check anyone can add.
