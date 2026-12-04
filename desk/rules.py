"""The allergen rules a food safety lead owns: what counts as each of the nine major US allergens,
and the known look-alikes that don't. A better keyword screen, and the baseline the model has to beat."""
import re

ALLERGENS = ["milk", "eggs", "fish", "crustaceans", "nuts", "peanuts", "gluten", "soybeans", "sesame-seeds"]

# Words that declare each allergen.
DECLARES = {
    "milk": r"\b(milk|cream|butter|buttermilk|butterfat|butter ?oil|whey|casein(ate)?|cheese|lactose|yogh?urt|ghee|curds?|milkfat)\b",
    "eggs": r"\b(eggs?|egg whites?|egg yolks?|albumin)\b",
    "fish": r"\b(fish|anchov(y|ies)|tuna|salmon|cod|pollock|tilapia|sardines?|trout|haddock)\b",
    "crustaceans": r"\b(shrimp|crab|lobster|crayfish|prawns?|crawfish)\b",
    "nuts": r"\b(almonds?|cashew\w*|pecans?|walnuts?|hazelnuts?|pistachios?|macadamias?|macadamia nuts?|brazil nuts?|pine nuts?)\b",
    "peanuts": r"\b(peanuts?)\b",
    "gluten": r"\b(wheat|semolina|durum|spelt|farina|graham)\b",  # wheat only: barley, rye and oats are not one of the nine
    "soybeans": r"\b(soy|soya|soybeans?|tofu|edamame|lecitina de soya)\b",
    "sesame-seeds": r"\b(sesame|tahini)\b",
}

# Look-alikes that do not declare the allergen, removed before matching.
NOT_DECLARATIONS = [
    r"cocoa butter", r"cacao butter", r"shea butter", r"cream of tartar",
    r"coconut (milk|cream)", r"(oat|almond|cashew|rice|coconut|macadamia|hemp|pea|soy) ?milk",  # the plant is matched on its own
    r"(peanut|almond|cashew|sunflower|seed|nut|apple|soy ?nut) butter",
    r"non[- ]?dairy[\w ]*", r"dairy[- ]free[\w ]*", r"not from milk", r"(peanut|nut|egg|milk|soy|gluten|wheat)[- ]free",
    r"(highly )?refined (peanut|soybean|soy) oil", r"(soybean|soy)( (and|or|and/or) [\w ]+?)? oil",
    r"vegetable ?oils? \([^)]*\)",
    r"buckwheat",
]
# Trace statements are warnings, not ingredients.
TRACES = re.compile(r"(may (also )?contain|may be present|may include traces|traces? of|(contains )?trace amounts? of|"
                    r"(made|manufactured|produced|processed|packed|packaged) (in|on|with) [\w ,&-]*?(facility|equipment|line|plant|premises))[^.]*\.?", re.I)


def clean(text: str) -> str:
    t = text.lower() if isinstance(text, str) else ""
    t = TRACES.sub(" ", t)
    for p in NOT_DECLARATIONS:
        t = re.sub(p, lambda m: " " + m.group(0).split()[0] + " " if m.group(0).split()[0] in ("oat", "almond", "cashew", "rice", "macadamia", "hemp", "soy", "peanut", "sunflower") else " ", t)
    return t


def declared(text: str) -> dict[str, str]:
    """Allergen -> the words that declare it, after removing look-alikes and trace statements."""
    t = clean(text)
    return {a: m.group(0) for a, p in DECLARES.items() if (m := re.search(p, t))}


def naive(text: str) -> dict[str, str]:
    """The first keyword screen from the diagnostic, kept to compare against."""
    A = {"milk": r"\b(milk|cream|butter|whey|casein|cheese|lactose|yogurt)\b", "eggs": r"\beggs?\b|\balbumin\b",
         "fish": r"\b(fish|anchov|tuna|salmon|cod|pollock)", "crustaceans": r"\b(shrimp|crab|lobster|crayfish|prawn)",
         "nuts": r"\b(almond|cashew|pecan|walnut|hazelnut|pistachio|macadamia|brazil nut)", "peanuts": r"\bpeanut",
         "gluten": r"\b(wheat|barley|rye|spelt|malt)\b", "soybeans": r"\bsoy|soya|soybean", "sesame-seeds": r"\bsesame"}
    t = text.lower() if isinstance(text, str) else ""
    return {a: m.group(0) for a, p in A.items() if (m := re.search(p, t))}
