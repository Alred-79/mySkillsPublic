#!/usr/bin/env python3
"""PreToolUse/PostToolUse hook: keep a reserve of the 5-hour and weekly limits.

Interactive sessions: at SOFT, no new subagents or workflows and a one-time wrap-up
note; at HARD, stop once (your next message carries on).
Unattended queue runs (CLAUDE_UNATTENDED=1): wrap up at SOFT, stop at UNATTENDED_STOP.
Turn off for one 5-hour window: touch <this folder>/state/reserve-off
"""
import json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import usage

SOFT = {'session': 90, 'week': 95}
HARD = {'session': 95, 'week': 98}
UNATTENDED_STOP = {'session': 93, 'week': 97}
CQ = os.path.join(usage.HERE, 'cq')


def over(data, limits):
    for key, limit in limits.items():
        pct = usage.percent(data, key)
        if pct >= limit:
            return f"{'5-hour' if key == 'session' else 'weekly'} usage is at {pct:.0f}%"
    return None


def once(data, name):
    """True the first time `name` is seen in the current 5-hour window."""
    window = int(((data or {}).get('session') or {}).get('resets_at') or time.time() // 18000)
    path = os.path.join(usage.STATE, f'mark-{window}-{name}')
    try:
        os.close(os.open(path, os.O_CREAT | os.O_EXCL))
        return True
    except FileExistsError:
        return False


UNATTENDED_WRAP = ('. Keep the reserve: start no new work. Write what is done and what is left to the handoff file '
                   'named in your task, then stop. The queue carries on after the reset.')


def decide(hook, data, unattended):
    event = hook.get('hook_event_name')
    who = f"{hook.get('session_id', 'x')}-{hook.get('agent_id', 'main')}"
    soft = over(data, SOFT)
    if not soft:
        return None
    wrap = (f"{soft}. Keep the reserve: start no new work. Finish the current step, write a short handoff "
            f"note (done, next step, file paths), and queue the rest with: "
            f"{CQ} add <name> --cwd <dir> --then '<instructions that point at the note>'")
    if unattended:
        wrap = soft + UNATTENDED_WRAP
    if event == 'PreToolUse':
        stop = over(data, UNATTENDED_STOP if unattended else HARD)
        if stop and (unattended or once(data, f'halt-{who}')):
            reason = f'{stop}: stopped to keep your reserve. ' + (
                'The queue will retry after the reset.' if unattended else 'Send another message to carry on.')
            # continue=False alone ends the turn but still runs this call, so refuse it too.
            return {'continue': False, 'stopReason': reason, 'hookSpecificOutput': {
                'hookEventName': event, 'permissionDecision': 'deny', 'permissionDecisionReason': reason}}
        if hook.get('tool_name') in ('Agent', 'Task', 'Workflow'):
            return {'hookSpecificOutput': {'hookEventName': event, 'permissionDecision': 'deny',
                    'permissionDecisionReason': wrap}}
        return None
    if event == 'PostToolUse' and once(data, f'warn-{who}'):
        return {'hookSpecificOutput': {'hookEventName': event, 'additionalContext': wrap}}
    return None


def main():
    if os.environ.get('CLAUDE_GUARD_PROBE'):
        return
    hook = json.load(sys.stdin)
    os.makedirs(usage.STATE, exist_ok=True)
    usage.refresh_in_background()
    try:
        if time.time() - os.path.getmtime(os.path.join(usage.STATE, 'reserve-off')) < 5 * 3600:
            return
    except OSError:
        pass
    out = decide(hook, usage.cached(), bool(os.environ.get('CLAUDE_UNATTENDED')))
    if out:
        print(json.dumps(out))


if __name__ == '__main__':
    try:
        main()
    except Exception as e:  # never break a session because the guard failed
        print(f'usage guard: {e}', file=sys.stderr)
