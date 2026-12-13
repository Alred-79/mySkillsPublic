#!/usr/bin/env python3
"""Plan usage, read from `claude -p /usage` (a local command: no model call, no cost)."""
import datetime, json, os, re, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.environ.get('CLAUDE_GUARD_STATE') or os.path.join(HERE, 'state')
CACHE = os.path.join(STATE, 'usage.json')
MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()


def claude_bin():
    return shutil.which('claude') or os.path.expanduser('~/.local/bin/claude')


def reset_epoch(text, now=None):
    """'resets Dec 12 at 11pm (America/New_York)' -> epoch seconds. The printed zone wins; else machine-local."""
    m = re.search(r'resets (\w{3}) (\d+) at (\d+)(?::(\d+))?\s*([ap]m)', text)
    if not m or m.group(1) not in MONTHS:
        return None
    now = now or datetime.datetime.now()
    hour = int(m.group(3)) % 12 + (12 if m.group(5) == 'pm' else 0)
    when = datetime.datetime(now.year, MONTHS.index(m.group(1)) + 1, int(m.group(2)), hour, int(m.group(4) or 0))
    zone = re.match(r'\s*\(([^)]+)\)', text[m.end():])
    if zone:
        try:
            import zoneinfo  # Python 3.9+
            when = when.replace(tzinfo=zoneinfo.ZoneInfo(zone.group(1)))
        except Exception:
            pass  # unknown zone name: keep machine-local
    if when.replace(tzinfo=None) < now - datetime.timedelta(days=30):
        when = when.replace(year=now.year + 1)
    return when.timestamp()


def parse(text):
    out = {}
    for key, pattern in (('session', r'Current session:.*'), ('week', r'Current week \(all models\):.*')):
        line = re.search(pattern, text)
        pct = line and re.search(r'(\d+(?:\.\d+)?)% used', line.group(0))
        if pct:
            out[key] = {'pct': float(pct.group(1)), 'resets_at': reset_epoch(line.group(0))}
    return out


def refresh(timeout=60):
    """Probe usage. {} means the account has no plan windows (API key); None means unknown."""
    env = dict(os.environ, CLAUDE_GUARD_PROBE='1')
    try:
        raw = subprocess.run(
            [claude_bin(), '-p', '/usage', '--no-session-persistence', '--strict-mcp-config', '--output-format', 'json'],
            capture_output=True, text=True, timeout=timeout, env=env, cwd=STATE).stdout
        result = json.loads(raw)['result']
        data = parse(result)
    except Exception as e:
        print(f'usage probe failed: {e}', file=sys.stderr)
        return None
    # Accounts billed per token get a cost summary instead of usage windows.
    no_plan = re.search(r'(?m)^(Total|Estimated) cost:', result) and 'your subscription' not in result
    if not data and not no_plan:
        return None
    data['at'] = time.time()
    tmp = f'{CACHE}.{os.getpid()}'
    with open(tmp, 'w') as f:
        json.dump(data, f)
    os.replace(tmp, CACHE)
    return data


def cached():
    try:
        with open(CACHE) as f:
            return json.load(f)
    except Exception:
        return None


def percent(data, key):
    """Current percentage, treating a window whose reset time has passed as empty."""
    window = (data or {}).get(key) or {}
    if window.get('resets_at') and window['resets_at'] <= time.time():
        return 0.0
    return window.get('pct', 0.0)


def refresh_in_background(max_age=120):
    """Start one detached probe if the cache is older than max_age seconds."""
    data = cached()
    if data and time.time() - data.get('at', 0) < max_age:
        return
    lock = os.path.join(STATE, 'probe.lock')
    try:
        if time.time() - os.path.getmtime(lock) < 60:
            return
    except OSError:
        pass
    open(lock, 'w').close()
    subprocess.Popen([sys.executable, os.path.abspath(__file__)], stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)


if __name__ == '__main__':
    os.makedirs(STATE, exist_ok=True)
    print(json.dumps(refresh()))
