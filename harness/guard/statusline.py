#!/usr/bin/env python3
"""Status line: model name and 5h/7d usage from the status line input."""
import json, sys
try:
    d = json.load(sys.stdin)
except Exception:
    sys.exit(0)
rl = d.get('rate_limits') or {}
parts = [(d.get('model') or {}).get('display_name', 'Claude')]
for key, label in (('five_hour', '5h'), ('seven_day', 'week')):
    pct = (rl.get(key) or {}).get('used_percentage')
    if pct is not None:
        parts.append(f'{label} {pct:.0f}%')
print(' | '.join(parts))
