#!/usr/bin/env python3
"""PreToolUse hook: send work to the cheaper agent.

1. `general-purpose` (or no subagent_type) is rerouted to `all-skills-worker`: same tools, Sonnet, turn cap.
2. Web search/fetch from an Opus or Fable main thread is refused in favour of `web-researcher` (Sonnet).
3. The two web agents always run on Sonnet, whatever model the caller passed.
"""
import json, os, re, sys


def main_model(transcript_path):
    with open(transcript_path, 'rb') as f:
        f.seek(0, os.SEEK_END)
        f.seek(max(0, f.tell() - 400_000))
        found = re.findall(rb'"model":"(claude-[a-z0-9-]+)', f.read())
    return found[-1].decode() if found else ''


def decide(hook):
    tool, args = hook.get('tool_name'), hook.get('tool_input') or {}
    if tool in ('Agent', 'Task') and args.get('subagent_type', 'general-purpose') == 'general-purpose':
        return {'hookSpecificOutput': {'hookEventName': 'PreToolUse',
                'updatedInput': dict(args, subagent_type='all-skills-worker')}}
    if (tool in ('Agent', 'Task') and args.get('subagent_type') in ('web-researcher', 'research-worker')
            and re.search(r'opus|fable|mythos', args.get('model') or '')):
        return {'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'updatedInput': dict(args, model='sonnet')}}
    if tool in ('WebSearch', 'WebFetch') and not hook.get('agent_id'):
        if re.search(r'opus|fable|mythos', main_model(hook['transcript_path'])):
            return {'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
                    'permissionDecisionReason': 'Internet searches run on Sonnet here: spawn the '
                    '`web-researcher` agent with your question instead of searching from this model.'}}
    return None


if __name__ == '__main__':
    try:
        if not os.environ.get('CLAUDE_GUARD_PROBE'):
            out = decide(json.load(sys.stdin))
            if out:
                print(json.dumps(out))
    except Exception as e:
        print(f'route hook: {e}', file=sys.stderr)
