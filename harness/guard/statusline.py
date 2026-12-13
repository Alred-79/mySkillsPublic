#!/usr/bin/env python3
"""Status line: show 5h/7d usage and cache it for the usage guard."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import usage
STATE = usage.STATE
try:
    d = json.load(sys.stdin)
except Exception:
    sys.exit(0)
try:
    os.makedirs(STATE, exist_ok=True)
    with open(os.path.join(STATE, 'statusline-last.json'), 'w') as f:
        json.dump({'seen': time.time(), 'entrypoint': os.environ.get('CLAUDE_CODE_ENTRYPOINT'),
                   'rate_limits': d.get('rate_limits')}, f)
except OSError:
    pass
rl = d.get('rate_limits') or {}
parts = [(d.get('model') or {}).get('display_name', 'Claude')]
for key, label in (('five_hour', '5h'), ('seven_day', 'week')):
    pct = (rl.get(key) or {}).get('used_percentage')
    if pct is not None:
        parts.append(f'{label} {pct:.0f}%')
print(' | '.join(parts))
