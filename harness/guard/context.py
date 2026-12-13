#!/usr/bin/env python3
"""Add the harness rules that only one side needs: rules/orchestrator.md to a session, rules/subagent.md to a worker.

CLAUDE.md reaches both sides, so it holds only what both need. Fails open: on any error it adds nothing.
"""
import json, os, sys

RULES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'rules')
FILES = {'SessionStart': 'orchestrator.md', 'SubagentStart': 'subagent.md'}
LEAN = {'Explore', 'web-researcher'}  # these set omitClaudeMd to stay small; their prompts carry what they need


def decide(data, rules=RULES):
    event = data.get('hook_event_name')
    if event not in FILES or (event == 'SubagentStart' and data.get('agent_type') in LEAN):
        return None
    with open(os.path.join(rules, FILES[event])) as f:
        text = f.read().strip()
    return {'hookSpecificOutput': {'hookEventName': event, 'additionalContext': text}}


if __name__ == '__main__':
    try:
        out = decide(json.load(sys.stdin))
        if out:
            print(json.dumps(out))
    except Exception as e:
        print(f'harness rules not added: {e}', file=sys.stderr)
