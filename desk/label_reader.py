"""Read the ingredient list off a product label photo, for listings with no supplier record.

One call per photo. The model returns the ingredient list exactly as printed, plus whether it could
read it all, so a reviewer knows when to check the photo. Allergens are not decided here: the rules
file (desk/rules.py) screens the text the model returns, and a person approves.
"""
import json
from dataclasses import dataclass

import anthropic

MODEL = "claude-opus-5-5"
PRICE_PER_MTOK = {"claude-opus-5-5": (4.00, 20.00), "claude-sonnet-5-5": (2.00, 10.00), "claude-haiku-5-5": (0.10, 0.50)}

SYSTEM = """You read product label photos for a grocery retailer's content desk.

Find the ingredient list on the label and copy it exactly as printed: same words, same order, same \
brackets and percentages. Include any "contains" allergen statement that follows the list, because \
reviewers rely on it. Do not include nutrition facts, directions, or marketing text.

If the label is in several languages, copy only the English ingredient list. If there is no English \
list, copy the list in the language shown and say which language it is.

Never guess a word you cannot read. Write [illegible] in its place and set complete to false. If the \
list runs off the edge of the photo or is hidden by glare or a fold, set complete to false and say \
where it stops."""

SCHEMA = {
    "type": "object",
    "properties": {
        "found": {"type": "boolean", "description": "Whether the photo shows an ingredient list at all."},
        "ingredients": {"type": "string", "description": "The ingredient list exactly as printed, or an empty string."},
        "language": {"type": "string", "description": "Language of the copied list, for example en or es."},
        "complete": {"type": "boolean", "description": "False if any part was illegible or cut off."},
        "note": {"type": "string", "description": "One sentence for the reviewer: what could not be read and where, or an empty string."},
    },
    "required": ["found", "ingredients", "language", "complete", "note"],
    "additionalProperties": False,
}


@dataclass
class Reading:
    found: bool
    ingredients: str
    language: str
    complete: bool
    note: str
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    stop_reason: str


def read_label(image_url: str, client: anthropic.Anthropic | None = None, model: str = MODEL,
               effort: str = "medium") -> Reading:
    client = client or anthropic.Anthropic()
    response = client.beta.messages.create(
        model=model,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",  # a declined request is re-run on a fallback model in the same call
        output_config={"effort": effort, "format": {"type": "json_schema", "schema": SCHEMA}},
        system=SYSTEM,
        messages=[{"role": "user", "content": [
            {"type": "image", "source": {"type": "url", "url": image_url}},
            {"type": "text", "text": "Copy the ingredient list from this label."},
        ]}],
    )
    usage = response.usage
    cin, cout = PRICE_PER_MTOK.get(response.model, PRICE_PER_MTOK[model])
    cost = (usage.input_tokens * cin + usage.output_tokens * cout) / 1e6
    if response.stop_reason == "refusal":
        return Reading(False, "", "", False, "the model declined to read this image", response.model,
                       usage.input_tokens, usage.output_tokens, cost, "refusal")
    text = next((b.text for b in response.content if b.type == "text"), "{}")
    data = json.loads(text)
    return Reading(data["found"], data["ingredients"], data["language"], data["complete"], data["note"],
                   response.model, usage.input_tokens, usage.output_tokens, cost, response.stop_reason)
