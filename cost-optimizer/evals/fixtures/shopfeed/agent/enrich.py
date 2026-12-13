"""Per-item product enrichment. Runs the model over every item in the feed.

Feeds are large (tens of thousands of items) and this runs on every full re-ingest, so this
file is on the hot path for LLM spend.
"""

import json
import anthropic

client = anthropic.Anthropic()

# A large, fixed policy + taxonomy + few-shot block. Identical on every call.
ENRICHMENT_SYSTEM = """You are a product-catalog enrichment assistant.
<taxonomy>
... (about 6,000 tokens of fixed category taxonomy, brand rules, and few-shot examples) ...
</taxonomy>
Return category, a one-line summary, and up to 5 tags.
"""


def enrich_item(item: dict) -> dict:
    resp = client.messages.create(
        model="claude-opus-4-8",
        max_tokens=512,
        system=ENRICHMENT_SYSTEM,
        messages=[{"role": "user", "content": json.dumps(item)}],
    )
    return json.loads(next(b.text for b in resp.content if b.type == "text"))


def enrich_feed(items: list[dict]) -> list[dict]:
    return [enrich_item(it) for it in items]
