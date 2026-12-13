"""Support agent: answers merchant questions using a few tools.

Runs whenever a merchant opens a support chat. Loops calling the model with tools until the
model stops asking for tools.
"""

import anthropic

client = anthropic.Anthropic()

TOOLS = [
    {"name": "lookup_order", "description": "Look up an order by id", "input_schema": {
        "type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]}},
    {"name": "lookup_shipment", "description": "Look up a shipment", "input_schema": {
        "type": "object", "properties": {"tracking": {"type": "string"}}, "required": ["tracking"]}},
]


def run_support_agent(question: str) -> str:
    messages = [{"role": "user", "content": question}]

    while True:
        resp = client.messages.create(
            model="claude-opus-4-8",
            max_tokens=4096,
            tools=TOOLS,
            messages=messages,
        )
        if resp.stop_reason != "tool_use":
            return next(b.text for b in resp.content if b.type == "text")

        messages.append({"role": "assistant", "content": resp.content})
        tool_results = []
        for block in resp.content:
            if block.type == "tool_use":
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": _dispatch(block.name, block.input),
                })
        messages.append({"role": "user", "content": tool_results})


def _dispatch(name, args):
    # stubbed tool execution
    return "not found"
