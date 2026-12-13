#!/usr/bin/env python3
"""Stop hook: a long run ends with a wrap-up that stands on its own (the format is in the session rules).

Claude Code lists in-flight work in background_tasks, so this acts only once the run is really over.
It asks once, and fails open.
"""
import json, re, sys

MANY_CALLS = 15
# A server left running on purpose never finishes, so it does not count as work still in flight.
# Matched where a server is launched, so that `--start-epoch 3` or `--split dev` is not one.
SERVER = re.compile(r'''
      \b(npm|pnpm|yarn|bun|make)\b[^;&|]*?[\s:](dev|start|serve|watch|preview)(?![\w-])
    | \b(npx|next|nuxt|astro|remix|wrangler|netlify|vercel|ng|hugo|mkdocs|jekyll|firebase|webpack|cargo)\s+
      (dev|start|serve|server|watch|preview)(?![\w-])
    | (^|[;&|]\s*)serve\s
    | \b(http\.server|runserver|uvicorn|gunicorn|flask\s+run|rails\s+(s|server))(?![\w-])
    | \bvite(?![\w.-]|\s+build)
    | (?<!\S)--watch(?![\w-])
    | \bserver\.(js|ts|mjs|cjs|py)\b
''', re.X)
HEADING = re.compile(r'(?mi)^#{1,3}\s*wrap-?up\b')
REASON = ('This run used subagents or many steps, and the user may be coming back to it cold. End with a short '
          '"## Wrap-up" that stands on its own: You asked, Result, State now, Needs you, Worth knowing (include '
          'problems and decisions from earlier in the run). Do not redo any work.')


def is_prompt(entry):
    """A message the user sent, not a tool result, worker report, timer or compaction summary."""
    if entry.get('type') != 'user' or entry.get('isSidechain') or entry.get('isMeta') or entry.get('isCompactSummary'):
        return False
    if (entry.get('origin') or {'kind': 'human'}).get('kind') != 'human':
        return False
    content = entry.get('message', {}).get('content')
    if isinstance(content, list):
        return not any(isinstance(b, dict) and b.get('type') == 'tool_result' for b in content)
    return bool(content) and not content.startswith('<local-command')


def run_size(transcript):
    """(tool calls, subagents started) since the user's last message."""
    calls = agents = 0
    with open(transcript, errors='replace') as f:
        for line in f:
            if '"user"' not in line and '"tool_use"' not in line:
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if is_prompt(entry):
                calls = agents = 0
            elif entry.get('type') == 'assistant' and not entry.get('isSidechain'):
                for block in entry.get('message', {}).get('content') or []:
                    if isinstance(block, dict) and block.get('type') == 'tool_use':
                        calls += 1
                        agents += block.get('name') in ('Agent', 'Task')
    return calls, agents


def decide(data):
    tasks = data.get('background_tasks')
    if data.get('hook_event_name') != 'Stop' or data.get('stop_hook_active') or tasks is None:
        return None  # None: an older Claude Code cannot say whether work is still running
    if data.get('session_crons') or any(
            not (t.get('type') == 'shell' and SERVER.search(t.get('command', ''))) for t in tasks):
        return None
    if HEADING.search(data.get('last_assistant_message') or ''):
        return None
    calls, agents = run_size(data['transcript_path'])
    if not agents and calls < MANY_CALLS:
        return None
    return {'decision': 'block', 'reason': REASON}


if __name__ == '__main__':
    try:
        out = decide(json.load(sys.stdin))
        if out:
            print(json.dumps(out))
    except Exception as e:
        print(f'wrap-up check skipped: {e}', file=sys.stderr)
