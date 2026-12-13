#!/usr/bin/env python3
"""Stop hook: a long run ends with a wrap-up that stands on its own (the format is in the session rules).

Claude Code lists in-flight work in background_tasks, so this acts only once the run is really over.
A run that was still going when the user sent another message lasts until everything is done, so the wrap-up
covers every request since then. It asks once, and fails open.
"""
import json, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.environ.get('CLAUDE_GUARD_STATE') or os.path.join(HERE, 'state')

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
    | \b(node|nodemon|bun|deno|tsx|ts-node|python3?)\s+(\S*/)?server\.(js|ts|mjs|cjs|py)\b
''', re.X)
HEADING = re.compile(r'(?mi)^#{1,3}\s*wrap-?up\b')
REASON = ('This run used subagents or many steps, and the user may be coming back to it cold. End with a short '
          '"## Wrap-up" that stands on its own: You asked, Result, State now, Needs you, Worth knowing (include '
          'problems and decisions from earlier in the run). Do not redo any work.')
EVERY = ' Cover each of these requests, including any already answered along the way, with its result:'


def text_of(content):
    if isinstance(content, list):
        content = ' '.join(b.get('text', '') for b in content if isinstance(b, dict) and b.get('type') == 'text')
    return ' '.join(str(content or '').split())


def is_prompt(entry):
    """A message the user sent, not a tool result, worker report, timer or compaction summary."""
    if entry.get('type') != 'user' or entry.get('isSidechain') or entry.get('isMeta') or entry.get('isCompactSummary'):
        return False
    if (entry.get('origin') or {'kind': 'human'}).get('kind') != 'human':
        return False
    content = entry.get('message', {}).get('content')
    if isinstance(content, list):
        return not any(isinstance(b, dict) and b.get('type') == 'tool_result' for b in content)
    return bool(content) and not content.startswith(('<local-command', '<task-notification'))


def typed_meanwhile(entry):
    """A message the user typed while the model was working: logged as an attachment, not as a prompt."""
    a = entry.get('attachment') or {}
    return (entry.get('type') == 'attachment' and not entry.get('isSidechain') and a.get('type') == 'queued_command'
            and (a.get('origin') or {}).get('kind') == 'human' and a.get('commandMode', 'prompt') == 'prompt')


def run_size(transcript, since=None):
    """(tool calls, subagents started, requests, uuid of the first request) since the prompt `since`,
    or since the user's last prompt when `since` is None or no longer in the transcript."""
    calls = agents = 0
    requests, first, found = [], None, since is None
    with open(transcript, errors='replace') as f:
        for line in f:
            if '"user"' not in line and '"tool_use"' not in line and 'queued_command' not in line:
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if is_prompt(entry):
                if since is None or entry.get('uuid') == since:
                    calls = agents = 0
                    requests, first, found = [], entry.get('uuid'), True
                elif not found:
                    continue
                requests.append(text_of(entry['message'].get('content')))
            elif not found:
                continue
            elif typed_meanwhile(entry):
                requests.append(text_of(entry['attachment'].get('prompt')))
            elif entry.get('type') == 'assistant' and not entry.get('isSidechain'):
                for block in entry.get('message', {}).get('content') or []:
                    if isinstance(block, dict) and block.get('type') == 'tool_use':
                        calls += 1
                        agents += block.get('name') in ('Agent', 'Task')
    if not found:
        return run_size(transcript)
    return calls, agents, [r for r in requests if r], first


def open_run(session):
    """File holding the first prompt of a run that was still going at an earlier stop."""
    name = re.sub(r'[^\w-]', '', str(session or ''))[:100]
    return name and os.path.join(STATE, f'wrapup-{name}')


def remember(path, uuid):
    if not path or not uuid:
        return
    os.makedirs(STATE, exist_ok=True)
    for old in os.listdir(STATE):  # sessions that never finished
        p = os.path.join(STATE, old)
        if old.startswith('wrapup-') and time.time() - os.path.getmtime(p) > 7 * 86400:
            os.remove(p)
    with open(path, 'w') as f:
        f.write(uuid)


def decide(data):
    tasks = data.get('background_tasks')
    if data.get('hook_event_name') != 'Stop' or tasks is None:
        return None  # None: an older Claude Code cannot say whether work is still running
    path = open_run(data.get('session_id'))
    since = None
    if path and os.path.exists(path):
        with open(path) as f:
            since = f.read().strip()
    if data.get('session_crons') or any(
            not (t.get('type') == 'shell' and SERVER.search(t.get('command', ''))) for t in tasks):
        if since is None:  # still running: a message the user sends now joins this run
            remember(path, run_size(data['transcript_path'])[3])
        return None
    if since is not None:
        os.remove(path)  # everything is done; whatever happens next starts a new run
    if data.get('stop_hook_active') or HEADING.search(data.get('last_assistant_message') or ''):
        return None
    calls, agents, requests, _ = run_size(data['transcript_path'], since or None)
    if not agents and calls < MANY_CALLS:
        return None
    reason = REASON
    if len(requests) > 1:
        reason += EVERY + ''.join(f'\n- {r[:100]}' for r in requests[-12:])
    return {'decision': 'block', 'reason': reason}


if __name__ == '__main__':
    try:
        out = decide(json.load(sys.stdin))
        if out:
            print(json.dumps(out))
    except Exception as e:
        print(f'wrap-up check skipped: {e}', file=sys.stderr)
