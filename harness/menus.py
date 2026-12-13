#!/usr/bin/env python3
"""Skill menus and optional MCP tools for each installed agent.

Run after adding or removing skills or plugins:
    python3 <config dir>/harness/menus.py        (config dir = $CLAUDE_CONFIG_DIR or ~/.claude)

A menu row costs about 25 tokens; a skill's text loads only when the agent reads it.
Rule: one skill per job. Where a row names two, the first is the default and the second
is the escalation, and the row says when to escalate.
Skills that are not installed are left out of the menu, so a smaller install still works.
"""
import glob, json, os, re, sys

VERIFY = ('Before saying it works or is done', 'verification-before-completion')
TDD = ('Build a feature or fix, test first', 'test-driven-development')
DEBUG = ('Bug, failing test or regression', 'fix-issue')

MENUS = {
    'engineering-worker': [
        TDD, DEBUG,
        ('Plan a multi-step change, then carry the plan out', 'writing-plans executing-plans'),
        ('Carry out a plan by handing each task to a fresh subagent', 'subagent-driven-development'),
        ('Work in a separate worktree, then finish the branch', 'using-git-worktrees finishing-a-development-branch'),
        ('Ask for a code review, or act on one', 'requesting-code-review receiving-code-review'),
        ('Take working code to production', 'productionize'),
        ('Cost of a cloud or LLM setup', 'cost-optimizer'),
        ('Replace or upgrade a dependency', 'better-tools'),
        ('Explain a change you are shipping (escalate to microworld to watch a Python path run)',
         'explain-changes microworld'),
        ('Design a module or interface, or decide where a seam goes', 'codebase-design'),
        ('Write a schema or data migration', 'database-migrations'),
        ('Write or edit an agent skill', 'skill-creator'),
        VERIFY,
    ],
    'worker-sonnet': [TDD, DEBUG, ('Carry out a written plan', 'executing-plans'), VERIFY],
    'worker-opus': [
        DEBUG,
        ('Write an implementation plan', 'writing-plans'),
        ('Design a module or interface, or decide where a seam goes', 'codebase-design'),
        ('Split work across subagents', 'dispatching-parallel-agents'),
        ('Carry out a plan by handing each task to a fresh subagent', 'subagent-driven-development'),
        VERIFY,
    ],
    'frontend-worker': [
        ('New page, component or app', 'frontend-design'),
        ('Restyle an existing UI to an agreed taste level', 'revamp-ui'),
        ('3D, WebGL, shaders, animation and motion (leads; revamp-ui hands these over)', '3d-ui-optimizer'),
        TDD, DEBUG, VERIFY,
    ],
    'data-worker': [
        ('Statistics, tests, intervals, joins, leakage checks', 'statistician'),
        TDD, DEBUG, VERIFY,
    ],
    'writing-worker': [
        ('Explain a code change for readers', 'explain-changes'),
        VERIFY,
    ],
    'research-worker': [
        ('Find an existing agent skill for a need', 'skill-sourcer'),
        ('Find a better library or successor', 'better-tools'),
        ('Stress-test your own conclusions before you report', 'adversarial-verify'),
    ],
    'review-worker': [
        ('Verify a claim, answer, plan, analysis or diff', 'adversarial-verify'),
        ('Production readiness of a service', 'productionize'),
        ('An analysis or its statistics', 'statistician'),
    ],
    'security-worker': [
        ('Review a diff, branch or PR', 'differential-review'),
        ('Unsafe defaults, fail-open config, hardcoded secrets', 'insecure-defaults'),
        ('Dependencies and supply chain', 'supply-chain-risk-auditor'),
        ('Static scan with Semgrep', 'semgrep'),
        ('Easy-to-misuse APIs', 'sharp-edges'),
        ('GitHub Actions that run AI agents', 'agentic-actions-auditor'),
        VERIFY,
    ],
    'orchestrator': [
        ('Plan the job before dispatching', 'writing-plans'),
        ('Run independent tasks in parallel', 'dispatching-parallel-agents'),
        VERIFY,
    ],
    'browser-worker': [('Check a deployed or preview UI before shipping', 'browser-qa'), VERIFY],
}

# MCP tools an agent gets only when the plugin that provides them is installed and enabled.
# An agent whose tools list names a missing server can fail to launch, so these are added at install time.
AGENT_MCP = {
    'frontend-worker': ['playwright'],
    'browser-worker': ['playwright'],
    'engineering-worker': ['playwright'],
    'data-worker': ['playwright'],
    'review-worker': ['playwright'],
    'web-researcher': ['context7', 'playwright'],
    'research-worker': ['context7', 'playwright'],
}
MCP_TOOL = {
    'playwright': 'mcp__plugin_playwright_playwright',
    'context7': 'mcp__plugin_context7_context7',
}

def footer(rows, lines):
    """The rules under a menu, naming only what this menu actually contains."""
    table = '\n'.join(lines)
    notes = ['`{a,b}` means one folder per name.'] if '{' in table else []
    if '*' in table:
        notes.append('A `*` is a version folder: take the newest.')
    notes.append('Paths inside a skill are relative to its folder.')
    verify = ', plus the verification one before you report' if VERIFY in rows else ''
    return '\n'.join([
        f'- Read only the skill that matches the task, two at most{verify}. Skip this for a trivial task.',
        '- ' + ' '.join(notes),
        '- You cannot ask the user. Where a skill says to ask, take the safe default and say so. Never install '
        'software or send code or data to an outside service; report that it is needed instead.'])


HEADING = '## Skills: read the one that fits before you start'


def config_dir():
    return os.environ.get('CLAUDE_CONFIG_DIR') or os.path.expanduser('~/.claude')


def load_json(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def enabled_plugins(cfg):
    """Plugin key ('name@marketplace') -> install path, for installed and enabled plugins."""
    installed = load_json(os.path.join(cfg, 'plugins', 'installed_plugins.json'), {}).get('plugins', {})
    enabled = load_json(os.path.join(cfg, 'settings.json'), {}).get('enabledPlugins', {})
    out = {}
    for key, entries in installed.items():
        if enabled.get(key) and entries:
            out[key] = entries[0].get('installPath', '')
    return out


def skill_dirs(cfg):
    """Skill name -> folder, with plugin version folders replaced by *."""
    roots = [os.path.join(cfg, 'skills', '*', 'SKILL.md')]
    roots += [os.path.join(p, '**', 'SKILL.md') for p in enabled_plugins(cfg).values() if p]
    found = {}
    for pattern in roots:
        for f in sorted(glob.glob(pattern, recursive=True)):
            folder = os.path.dirname(f)
            m = re.match(r'(.*/plugins/cache/[^/]+/[^/]+/)[^/]+(/.*)?$', folder)
            found.setdefault(os.path.basename(folder), (m.group(1) + '*' + (m.group(2) or '')) if m else folder)
    return found


def menu(rows, dirs, missing):
    home = os.path.expanduser('~')
    lines = ['| When | Read |', '|---|---|']
    for when, names in rows:
        groups = {}
        for name in names.split():
            if name in dirs:
                groups.setdefault(os.path.dirname(dirs[name]), []).append(name)
            else:
                missing.add(name)
        cells = []
        for parent, group in groups.items():
            leaf = group[0] if len(group) == 1 else '{' + ','.join(group) + '}'
            shown = '~' + parent[len(home):] if parent.startswith(home + '/') else parent
            cells.append(f'`{shown}/{leaf}/SKILL.md`')
        if cells:
            lines.append(f'| {when} | {" ".join(cells)} |')
    return lines


def add_mcp_tools(text, agent, plugins):
    wanted = [MCP_TOOL[p] for p in AGENT_MCP.get(agent, [])
              if any(k.split('@')[0] == p for k in plugins)]
    m = re.search(r'^tools: (.*)$', text, flags=re.M)
    if not m or not wanted:
        return text
    tools = [t.strip() for t in m.group(1).split(',') if not t.strip().startswith('mcp__')]
    return text[:m.start(1)] + ', '.join(tools + wanted) + text[m.end(1):]


def render(agent, text, dirs, plugins, missing):
    """Return the agent file text with MCP tools and the skills menu filled in."""
    text = add_mcp_tools(text, agent, plugins)
    text = re.sub(r'\n*' + re.escape(HEADING) + r'.*?(?=\n## |\Z)', '', text, count=1, flags=re.S).rstrip() + '\n'
    rows = MENUS.get(agent)
    if not rows:
        return text
    lines = menu(rows, dirs, missing)
    if len(lines) == 2:
        return text
    return text + f'\n{HEADING}\n\n' + '\n'.join(lines) + f'\n\n{footer(rows, lines)}\n'


def regenerate(cfg, agents):
    """Rewrite the named installed agents in place. Returns the set of skills not found."""
    dirs, plugins, missing = skill_dirs(cfg), enabled_plugins(cfg), set()
    for agent in agents:
        path = os.path.join(cfg, 'agents', agent + '.md')
        if not os.path.exists(path):
            continue
        with open(path) as f:
            text = f.read()
        new = render(agent, text, dirs, plugins, missing)
        if new != text:
            with open(path, 'w') as f:
                f.write(new)
    return missing


if __name__ == '__main__':
    cfg = config_dir()
    manifest = load_json(os.path.join(cfg, 'harness', 'manifest.json'), {})
    names = [os.path.splitext(os.path.basename(p))[0] for p in manifest.get('agents', [])] or list(MENUS)
    missing = regenerate(cfg, names)
    print(f'menus written for {len(names)} agents')
    if missing:
        print('no installed skill by these names, left out of menus: ' + ' '.join(sorted(missing)), file=sys.stderr)
