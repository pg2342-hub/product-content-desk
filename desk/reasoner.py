"""Write the reason a reviewer sees for one allergen flag.

The rules file (desk/rules.py) decides what to flag. For each flag, the model reads both ingredient
lists and says which of three things happened, with one sentence the reviewer can check in seconds.
It can also say the flag is a false alarm, which the reviewer then confirms or overrules.
"""
import json
from dataclasses import dataclass

import anthropic

MODEL = "claude-haiku-5-5"
PRICE = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.00, 10.00), "claude-opus-5-5": (4.00, 20.00)}

SYSTEM = """You help a grocery retailer's content desk check allergen information on product listings.

You get the supplier's ingredient list, the listing's ingredient list and allergen tags, and the \
allergens a rules check flagged: the supplier's text declares them, the listing's tags don't.

Decide which case this is:
- "tag missing": the listing's own ingredient text names the allergen, but its allergen tags don't.
- "listing text incomplete": the listing's ingredient text doesn't name it. The text may be cut off, \
garbled from a photo, or from an older recipe.
- "different product": the two lists describe different products (for example a ravioli and a \
cereal bar), so the barcode is attached to the wrong record on one side. The reviewer must fix the \
record before anything else.
- "false alarm": the supplier's text doesn't really declare a major US allergen. Examples: cocoa \
butter, plant milks, highly refined oils, barley or rye, a "free" claim, or a may-contain warning.

Facts that are easy to get wrong:
- Lactose, whey, casein, butter and ghee all come from milk and declare milk.
- Soy lecithin declares soy. Only highly refined oils (such as refined soybean or peanut oil) are exempt.
- When in doubt, do not call it a false alarm. A reviewer can dismiss a flag; nobody sees a missed one.

Then write one sentence for the reviewer, under 30 words: quote the supplier's words that declare the \
allergen, and say what the listing has instead. Plain words, no jargon, no dashes."""

SCHEMA = {
    "type": "object",
    "properties": {
        "case": {"type": "string", "enum": ["tag missing", "listing text incomplete", "different product", "false alarm"]},
        "reason": {"type": "string"},
    },
    "required": ["case", "reason"],
    "additionalProperties": False,
}


@dataclass
class Reason:
    case: str
    reason: str
    cost_usd: float


def explain(supplier: str, listing: str, listing_tags: list[str], flagged: dict[str, str],
            client: anthropic.Anthropic | None = None, model: str = MODEL) -> Reason:
    client = client or anthropic.Anthropic()
    prompt = (f"Supplier ingredients:\n{supplier}\n\nListing ingredients:\n{listing}\n\n"
              f"Listing allergen tags: {', '.join(listing_tags) or 'none'}\n\n"
              "Flagged by the rules check (allergen: the supplier's word that matched):\n"
              + "\n".join(f"- {a}: {w}" for a, w in flagged.items()))
    response = client.messages.create(
        model=model, max_tokens=2000,
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        system=SYSTEM, messages=[{"role": "user", "content": prompt}],
    )
    cin, cout = PRICE[model]
    cost = (response.usage.input_tokens * cin + response.usage.output_tokens * cout) / 1e6
    if response.stop_reason == "refusal":
        return Reason("unclear", "The model declined to explain this one; check it by hand.", cost)
    data = json.loads(next(b.text for b in response.content if b.type == "text"))
    return Reason(data["case"], data["reason"], cost)
