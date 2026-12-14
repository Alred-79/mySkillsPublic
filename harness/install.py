#!/usr/bin/env python3
"""Install, update or remove the coding harness in a Claude Code config dir.

    ./install.sh                 install or update (safe to run again)
    ./install.sh --uninstall     undo everything this installer did
    options: --config-dir DIR (default $CLAUDE_CONFIG_DIR or ~/.claude), --skip-plugins

What it touches, all recorded in <config>/harness/manifest.json so uninstall can reverse it:
  agents/<name>.md            workers, the orchestrator, and agents nested in this repo's skills
  skills/<name>/              this repo's skills (without their evals) and the copies in third-party/
  harness/                    guard hooks, job queue, menu generator, orchestrator launcher, scheduler template,
                              and rules/: orchestrator.md and subagent.md, which hooks add to sessions and to workers
  settings.json               hooks, status line, autoCompactWindow and skillOverrides merged in, after a backup
  CLAUDE.md                   one marked block: the working rules that sessions and workers both need
  plugins                     third-party plugins from harness/plugins.json, installed from their own sources
It never loads the scheduler; the summary says how to.
"""
import argparse, datetime, json, os, re, shlex, shutil, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'harness'))
import menus  # noqa: E402

BEGIN = '<!-- coding-harness:begin (managed by mySkillsPublic install.py; edits inside are replaced) -->'
END = '<!-- coding-harness:end -->'
ABSENT = '__absent__'
MAIN_WINDOW = 400000
# Listed by name only, so the description costs the session no context. Still usable: workers read a skill by path.
# Test a skill before adding it: without its description the session stopped picking codebase-design and explain-changes.
SKILL_OVERRIDES = {name: 'name-only' for name in
                   ('prototype', 'better-tools', 'productionize', 'microworld', 'browser-qa', 'database-migrations')}
GUARD_FILES = ['guard.py', 'route.py', 'context.py', 'wrapup.py', 'usage.py', 'statusline.py', 'cq', 'tests.py']
RULE_FILES = ['shared.md', 'orchestrator.md', 'subagent.md']
HOOK_SCRIPTS = ['guard.py', 'route.py', 'context.py', 'wrapup.py']


def log(msg):
    print(msg, flush=True)


def load_json(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def write_json(path, data):
    tmp = path + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(data, f, indent=2)
        f.write('\n')
    os.replace(tmp, path)


def write_text(path, text):
    """Written whole or not at all, so an interruption never leaves the user's file cut short."""
    with open(path + '.tmp', 'w') as f:
        f.write(text)
    os.replace(path + '.tmp', path)


def put_back(original, path):
    shutil.copy2(original, path + '.tmp')
    os.replace(path + '.tmp', path)


def claude_cli(args, env):
    """Run a `claude plugin` command; None if it timed out."""
    try:
        return subprocess.run(args, capture_output=True, text=True, env=env, timeout=600)
    except subprocess.TimeoutExpired:
        return None


def why_failed(r):
    return 'timed out' if r is None else (r.stderr or r.stdout).strip()[:200]


def docstring_line(path):
    try:
        with open(path, errors='replace') as f:
            return next((line.strip() for line in f if line.startswith('"""')), None)
    except OSError:
        return None


def is_hand_installed(command, cfg):
    """Whether a hook command runs a copy of our hook script from <config>/guard, outside the harness dir."""
    try:
        words = shlex.split(command)
    except ValueError:
        return False
    for word in words:
        path = os.path.expanduser(os.path.expandvars(word))
        name = os.path.basename(path)
        if name in HOOK_SCRIPTS and os.path.realpath(os.path.dirname(path)) == os.path.realpath(
                os.path.join(cfg, 'guard')):
            ours = docstring_line(os.path.join(REPO, 'harness', 'guard', name))
            return ours is not None and docstring_line(path) == ours
    return False


def repo_skills():
    """Skill name -> source folder: this repo's own skills, then the copies in third-party/."""
    out = {}
    for root in (REPO, os.path.join(REPO, 'third-party')):
        for d in sorted(os.listdir(root)):
            if os.path.isfile(os.path.join(root, d, 'SKILL.md')):
                out.setdefault(d, os.path.join(root, d))
    return out


def frontmatter_name(path):
    with open(path) as f:
        text = f.read()
    m = re.match(r'---\n(.*?)\n---', text, flags=re.S)
    n = m and re.search(r'^name:\s*(\S+)', m.group(1), flags=re.M)
    return n.group(1) if n else None


def repo_agents():
    """Agent name -> source file: agents/ plus agents nested in skill folders (Claude Code does not find those)."""
    out = {}
    for f in sorted(os.listdir(os.path.join(REPO, 'agents'))):
        if f.endswith('.md'):
            out[f[:-3]] = os.path.join(REPO, 'agents', f)
    for src in repo_skills().values():
        folder = os.path.join(src, 'agents')
        for f in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            name = frontmatter_name(os.path.join(folder, f))
            if name:  # files without frontmatter are prompt templates the skill reads by path
                out[name] = os.path.join(folder, f)
    return out


class Install:
    def __init__(self, cfg, skip_plugins):
        self.cfg = os.path.abspath(cfg)
        self.h = os.path.join(self.cfg, 'harness')
        self.skip_plugins = skip_plugins
        self.py = shutil.which('python3') or sys.executable  # a stable path survives Python upgrades
        self.mpath = os.path.join(self.h, 'manifest.json')
        self.m = load_json(self.mpath, None)
        self.first = self.m is None
        if self.first:
            stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
            backup, n = os.path.join(self.cfg, 'backups', f'harness-{stamp}'), 1
            while os.path.exists(backup):  # never share one with an earlier run
                n += 1
                backup = os.path.join(self.cfg, 'backups', f'harness-{stamp}-{n}')
            self.m = {'version': 1, 'backup_dir': backup,
                      'skills': [], 'agents': [], 'replaced': {}, 'settings_prev': {}, 'settings_original': None,
                      'statusline_added': False, 'plugins_added': [], 'marketplaces_added': [],
                      'claude_md_created': False, 'overrides_added': []}
        self.backup = self.m['backup_dir']

    # ---- helpers
    def save(self):
        """Written after every change, so that an interrupted install can be rerun or uninstalled."""
        write_json(self.mpath, self.m)

    def keep_original(self, path):
        """Before first replacing a file or folder we did not create, move it into the backup dir."""
        saved = self.m['replaced'].get(path)
        if not os.path.lexists(path) or (saved and os.path.lexists(saved)):
            return
        rel = os.path.relpath(path, self.cfg)
        dest = os.path.join(self.backup, 'replaced', rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        self.m['replaced'][path] = dest
        self.save()  # recorded before the move; uninstall skips a record whose move never happened
        shutil.move(path, dest)
        log(f'  kept your existing {rel} in the backup dir')

    def hook_cmd(self, script):
        return f'"{self.py}" "{os.path.join(self.h, "guard", script)}"'

    def our_hooks(self):
        guard = {'type': 'command', 'command': self.hook_cmd('guard.py'), 'timeout': 15}
        route = {'type': 'command', 'command': self.hook_cmd('route.py'), 'timeout': 15}
        context = {'type': 'command', 'command': self.hook_cmd('context.py'), 'timeout': 15}
        wrapup = {'type': 'command', 'command': self.hook_cmd('wrapup.py'), 'timeout': 15}
        return {'PreToolUse': [{'matcher': '*', 'hooks': [guard]},
                               {'matcher': 'Agent|Task|WebSearch|WebFetch', 'hooks': [route]}],
                'PostToolUse': [{'matcher': '*', 'hooks': [guard]}],
                'SessionStart': [{'hooks': [context]}],
                'SubagentStart': [{'hooks': [context]}],
                'Stop': [{'hooks': [wrapup]}]}

    # ---- steps
    def files(self):
        os.makedirs(os.path.join(self.h, 'guard', 'state'), exist_ok=True)  # scheduler log lives here
        for f in GUARD_FILES:
            dst = os.path.join(self.h, 'guard', f)
            shutil.copy2(os.path.join(REPO, 'harness', 'guard', f), dst)
            os.chmod(dst, 0o755)
        for f in ('menus.py', 'install.py', 'plugins.json'):
            shutil.copy2(os.path.join(REPO, 'harness', f), os.path.join(self.h, f))
        os.makedirs(os.path.join(self.h, 'rules'), exist_ok=True)
        for f in RULE_FILES:
            with open(os.path.join(REPO, 'harness', 'rules', f)) as src:
                text = src.read().replace('{{HARNESS}}', self.h)
            with open(os.path.join(self.h, 'rules', f), 'w') as dst:
                dst.write(text)
        if os.path.exists(os.path.join(self.h, 'rules.md')):  # where earlier versions kept the one rules file
            os.remove(os.path.join(self.h, 'rules.md'))
        os.makedirs(os.path.join(self.h, 'bin'), exist_ok=True)
        launcher = os.path.join(self.h, 'bin', 'claude-orchestrator')
        env = '' if self.cfg == os.path.expanduser('~/.claude') else f'export CLAUDE_CONFIG_DIR="{self.cfg}"\n'
        with open(launcher, 'w') as f:
            f.write('#!/bin/sh\n# Main thread = orchestrator agent, compacting at 400k tokens.\n'
                    f'{env}exec claude --agent orchestrator --autocompact 400000 "$@"\n')
        os.chmod(launcher, 0o755)
        self.cheap_launcher(env)
        with open(os.path.join(REPO, 'harness', 'launchd', 'local.claude-queue.plist.template')) as f:
            plist = f.read()
        path_env = os.pathsep.join(p for p in [os.path.dirname(shutil.which('claude') or ''), '/usr/local/bin',
                                               '/opt/homebrew/bin', '/usr/bin', '/bin'] if p)
        plist = (plist.replace('{{PYTHON}}', self.py).replace('{{CQ}}', os.path.join(self.h, 'guard', 'cq'))
                 .replace('{{PATH}}', path_env).replace('{{CONFIG_DIR}}', self.cfg)
                 .replace('{{LOG}}', os.path.join(self.h, 'guard', 'state', 'scheduler.log')))
        os.makedirs(os.path.join(self.h, 'launchd'), exist_ok=True)
        with open(os.path.join(self.h, 'launchd', 'local.claude-queue.plist'), 'w') as f:
            f.write(plist)

    def cheap_launcher(self, env):
        """A low-cost chat session (about 3k tokens at first load). It loads no user settings, so it gets its prompt and tools as flags."""
        with open(os.path.join(REPO, 'agents', 'cheap-agent.md')) as f:
            _, head, body = f.read().split('---\n', 2)
        meta = dict(line.split(': ', 1) for line in head.splitlines())
        prompt = os.path.join(self.h, 'cheap-agent-prompt.md')
        with open(prompt, 'w') as f:
            f.write(body.lstrip())
        launcher = os.path.join(self.h, 'bin', 'cheap-agent')
        with open(launcher, 'w') as f:
            f.write('#!/bin/sh\n# Low-cost chat, about 3k tokens at first load: no user settings, hooks, plugins, MCP servers, skills or memory.\n'
                    f'{env}export CLAUDE_CODE_DISABLE_AUTO_MEMORY=1\n'
                    f'exec claude --model {meta["model"]} --system-prompt-file "{prompt}" \\\n'
                    f'  --tools "{meta["tools"].replace(" ", "")}" \\\n'
                    '  --setting-sources project --strict-mcp-config --disable-slash-commands "$@"\n')
        os.chmod(launcher, 0o755)

    def skills(self):
        root = os.path.join(self.cfg, 'skills')
        os.makedirs(root, exist_ok=True)
        for name, src in repo_skills().items():
            dst = os.path.join(root, name)
            if name not in self.m['skills']:
                self.keep_original(dst)
                self.m['skills'].append(name)
                self.save()
            if os.path.lexists(dst):
                shutil.rmtree(dst) if os.path.isdir(dst) and not os.path.islink(dst) else os.remove(dst)
            shutil.copytree(src, dst,
                            ignore=shutil.ignore_patterns('evals', '__pycache__', '.DS_Store'))
        log(f'  skills: {len(repo_skills())} installed')

    def agents(self):
        root = os.path.join(self.cfg, 'agents')
        os.makedirs(root, exist_ok=True)
        for name, src in repo_agents().items():
            dst = os.path.join(root, name + '.md')
            if name not in self.m['agents']:
                self.keep_original(dst)
                self.m['agents'].append(name)
                self.save()
            with open(src) as f:
                text = f.read()
            with open(dst, 'w') as f:
                f.write(text.replace('{{HARNESS}}', self.h))
        log(f'  agents: {len(self.m["agents"])} installed')

    def plugins(self):
        spec = load_json(os.path.join(REPO, 'harness', 'plugins.json'), {})
        claude = shutil.which('claude')
        if self.skip_plugins or not claude:
            log('  plugins: skipped' + ('' if claude else ' (claude CLI not on PATH)') +
                '; menus list only skills that are present')
            return
        env = dict(os.environ, CLAUDE_CONFIG_DIR=self.cfg)
        known = load_json(os.path.join(self.cfg, 'plugins', 'known_marketplaces.json'), {})
        for name, source in spec.get('marketplaces', {}).items():
            if name in known:
                continue
            added = self.m['marketplaces_added']
            if name not in added:
                added.append(name)  # recorded first: an interrupted add may still have happened
                self.save()
            r = claude_cli([claude, 'plugin', 'marketplace', 'add', source, '--scope', 'user'], env)
            if r is None or r.returncode != 0:
                log(f'  marketplace {name}: failed ({why_failed(r)})')
                if r is not None:
                    added.remove(name)
                    self.save()
        installed = load_json(os.path.join(self.cfg, 'plugins', 'installed_plugins.json'), {}).get('plugins', {})
        ok, failed = 0, []
        for p in spec.get('plugins', []):
            if p['id'] in installed:
                continue
            added = self.m['plugins_added']
            if p['id'] not in added:
                added.append(p['id'])
                self.save()
            r = claude_cli([claude, 'plugin', 'install', p['id'], '--scope', 'user'], env)
            if r is not None and r.returncode == 0:
                ok += 1
            else:
                failed.append(p['id'])
                if r is not None:  # after a timeout it may be half installed, so uninstall still tries it
                    added.remove(p['id'])
                    self.save()
        log(f'  plugins: {ok} installed, {len(spec.get("plugins", [])) - ok - len(failed)} already present'
            + (f', failed: {" ".join(failed)} (rerun later; the harness works without them)' if failed else ''))

    def settings(self):
        path = os.path.join(self.cfg, 'settings.json')
        s = load_json(path, None) or {}
        prev = self.m['settings_prev']
        if 'autoCompactWindow' not in prev:
            prev['autoCompactWindow'] = s.get('autoCompactWindow', ABSENT)
        s['autoCompactWindow'] = MAIN_WINDOW
        if 'statusLine' not in s:
            s['statusLine'] = {'type': 'command', 'command': self.hook_cmd('statusline.py')}
            self.m['statusline_added'] = True
        elif self.m['statusline_added']:
            s['statusLine']['command'] = self.hook_cmd('statusline.py')
        else:
            log('  status line: kept yours (the usage guard does not need it)')
        overrides = s.setdefault('skillOverrides', {})
        for name, mode in SKILL_OVERRIDES.items():
            if name not in overrides:  # a choice the user already made wins
                overrides[name] = mode
                self.m.setdefault('overrides_added', []).append(name)
        hooks = s.setdefault('hooks', {})
        strip_our_hooks(hooks, self.h)
        self.set_aside_copies(hooks)
        for event, groups in self.our_hooks().items():
            hooks.setdefault(event, []).extend(groups)
        self.save()  # what settings.json held before, recorded before it changes
        write_json(path, s)
        log(f'  settings.json: hooks, status line and autoCompactWindow {MAIN_WINDOW} merged')

    def set_aside_copies(self, hooks):
        """Hooks that run a hand-installed copy of these scripts would run twice; uninstall puts them back."""
        replaced = self.m.setdefault('hooks_replaced', [])
        for event in list(hooks):
            kept = []
            for i, group in enumerate(hooks[event]):
                inner = group.get('hooks', [])
                copies = [h for h in inner if is_hand_installed(h.get('command', ''), self.cfg)]
                if not copies:
                    kept.append(group)
                    continue
                if [event, i, dict(group, hooks=copies)] not in replaced:  # a rerun after an interruption
                    replaced.append([event, i, dict(group, hooks=copies)])
                log(f'  settings.json: {event} hook on your own copy of the guard replaced (uninstall restores it)')
                if len(copies) < len(inner):
                    kept.append(dict(group, hooks=[h for h in inner if h not in copies]))
            hooks[event] = kept

    def snapshot(self):
        """On the first run, back up settings.json and CLAUDE.md before anything (plugin installs included) edits them."""
        if not self.first:
            return
        for name, key in (('settings.json', 'settings_original'), ('CLAUDE.md', 'claude_md_created')):
            path = os.path.join(self.cfg, name)
            exists = os.path.exists(path)
            self.m[key] = exists if key == 'settings_original' else not exists
            if exists:
                os.makedirs(self.backup, exist_ok=True)
                shutil.copy2(path, os.path.join(self.backup, name))

    def claude_md(self):
        path = os.path.join(self.cfg, 'CLAUDE.md')
        text = open(path).read() if os.path.exists(path) else ''
        with open(os.path.join(self.h, 'rules', 'shared.md')) as f:
            rules = f.read().strip()
        block = f'{BEGIN}\n{rules}\n{END}'
        if BEGIN in text and END in text:
            text = text[:text.index(BEGIN)] + block + text[text.index(END) + len(END):]
        else:
            text = (text.rstrip() + '\n\n' if text.strip() else '') + block + '\n'
        write_text(path, text)
        log('  CLAUDE.md: rules block written')

    def run(self):
        try:
            self.steps()
        except KeyboardInterrupt:
            log('\nInstall interrupted. Run it again to finish, or with --uninstall to undo what was done.')
            sys.exit(130)

    def steps(self):
        log(f'Installing the coding harness into {self.cfg}')
        if self.first and os.path.isdir(self.h) and os.listdir(self.h):
            # uninstall deletes this folder, so it must not hold anything that is not ours
            sys.exit(f'{self.h} already exists and was not made by this installer; move it away and run again.')
        os.makedirs(self.h, exist_ok=True)
        self.snapshot()
        self.save()
        self.files()
        self.skills()
        self.agents()
        self.plugins()
        self.settings()
        self.claude_md()
        self.save()
        missing = menus.regenerate(self.cfg, self.m['agents'])
        if missing:
            log('  menus: no installed skill by these names, left out: ' + ' '.join(sorted(missing)))
        self.save()
        log(f'Done. Backup of what was there before: {self.backup}')
        log(f'Big multi-part jobs: {os.path.join(self.h, "bin", "claude-orchestrator")}')
        if sys.platform == 'darwin':
            log('Job queue scheduler (not loaded): cp '
                f'"{os.path.join(self.h, "launchd", "local.claude-queue.plist")}" ~/Library/LaunchAgents/ '
                '&& launchctl load ~/Library/LaunchAgents/local.claude-queue.plist')
        else:
            log(f'Job queue scheduler: run "{self.py} {os.path.join(self.h, "guard", "cq")} tick" from cron every 5 minutes')


def strip_our_hooks(hooks, harness_dir):
    """Remove hook entries whose command runs a script from this harness dir."""
    marker = os.path.join(harness_dir, 'guard') + os.sep
    for event in list(hooks):
        kept = []
        for group in hooks[event]:
            inner = [h for h in group.get('hooks', []) if marker not in h.get('command', '')]
            if inner:
                kept.append(dict(group, hooks=inner))
            elif not group.get('hooks'):
                kept.append(group)
        if kept:
            hooks[event] = kept
        else:
            del hooks[event]


def uninstall(cfg):
    cfg = os.path.abspath(cfg)
    h = os.path.join(cfg, 'harness')
    m = load_json(os.path.join(h, 'manifest.json'), None)
    if m is None:
        sys.exit(f'No harness manifest in {h}; nothing to uninstall.')
    log(f'Removing the coding harness from {cfg}')

    def save():
        write_json(os.path.join(h, 'manifest.json'), m)
    claude = shutil.which('claude')
    env = dict(os.environ, CLAUDE_CONFIG_DIR=cfg)
    for pid in reversed(m['plugins_added']):
        if claude and claude_cli([claude, 'plugin', 'uninstall', pid, '--scope', 'user'], env) is None:
            log(f'  plugin {pid}: uninstall timed out; remove it with /plugin')
    for name in reversed(m['marketplaces_added']):
        if claude and claude_cli([claude, 'plugin', 'marketplace', 'remove', name], env) is None:
            log(f'  marketplace {name}: removal timed out; remove it with /plugin')
    # Each copy of ours is struck from the manifest before any original is put back, so that a rerun after an
    # interruption never deletes an original it already restored.
    for key, path_of in (('skills', lambda n: os.path.join(cfg, 'skills', n)),
                         ('agents', lambda n: os.path.join(cfg, 'agents', n + '.md'))):
        while m[key]:
            p = path_of(m[key][-1])
            if os.path.isdir(p) and not os.path.islink(p):
                shutil.rmtree(p)
            elif os.path.lexists(p):
                os.remove(p)
            m[key].pop()
            save()
    for sub in ('skills', 'agents'):  # drop the folders if we left them empty
        try:
            os.rmdir(os.path.join(cfg, sub))
        except OSError:
            pass
    for path, saved in list(m['replaced'].items()):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.lexists(saved) and not os.path.lexists(path):
            shutil.move(saved, path)
        del m['replaced'][path]
        save()
    # settings.json: take out what we added; if nothing else changed, put the original bytes back
    spath = os.path.join(cfg, 'settings.json')
    s = load_json(spath, None)
    if s is not None:
        strip_our_hooks(s.get('hooks', {}), h)
        for event, i, group in m.get('hooks_replaced', []):
            groups = s.setdefault('hooks', {}).setdefault(event, [])
            if group not in groups:  # already put back by a run that stopped before the manifest was saved
                groups.insert(i, group)
        if not s.get('hooks'):
            s.pop('hooks', None)
        for key, value in m['settings_prev'].items():
            if value == ABSENT:
                s.pop(key, None)
            else:
                s[key] = value
        if m['statusline_added'] and os.path.join(h, 'guard') in json.dumps(s.get('statusLine', '')):
            s.pop('statusLine', None)
        for pid in m['plugins_added']:
            s.get('enabledPlugins', {}).pop(pid, None)
        for name in m.get('overrides_added', []):
            if s.get('skillOverrides', {}).get(name) == SKILL_OVERRIDES.get(name):
                s['skillOverrides'].pop(name)
        original = os.path.join(m['backup_dir'], 'settings.json')
        before = load_json(original, {}) if m['settings_original'] else {}
        for key in ('enabledPlugins', 'extraKnownMarketplaces', 'skillOverrides'):  # emptied by the plugin removals above
            if key in s and not s[key] and key not in before:
                s.pop(key)
        if m['settings_original'] and load_json(original, None) == s:
            put_back(original, spath)
        elif not m['settings_original'] and not s:
            os.remove(spath)
        else:
            write_json(spath, s)
        m['hooks_replaced'] = []  # put back; a rerun must not add them twice
        save()
    cpath = os.path.join(cfg, 'CLAUDE.md')
    if os.path.exists(cpath):
        text = open(cpath).read()
        if BEGIN in text and END in text:
            text = text[:text.index(BEGIN)].rstrip() + '\n' + text[text.index(END) + len(END):].lstrip('\n')
        text = text.strip()  # also when a rerun finds the block already gone
        original = os.path.join(m['backup_dir'], 'CLAUDE.md')
        if m['claude_md_created'] and not text:
            os.remove(cpath)
        elif os.path.exists(original) and open(original).read().strip() == text:
            put_back(original, cpath)
        else:
            write_text(cpath, text + '\n')
    queue = os.path.join(h, 'guard', 'queue')
    if os.path.isdir(queue) and os.listdir(queue):  # the user's job logs, results and handoff notes
        kept, n = os.path.join(m['backup_dir'], 'queue'), 1
        while os.path.exists(kept):
            n += 1
            kept = os.path.join(m['backup_dir'], f'queue-{n}')
        os.makedirs(m['backup_dir'], exist_ok=True)
        shutil.move(queue, kept)
        log(f'  queued jobs kept in {kept}')
    shutil.rmtree(h)
    log(f'Done. The backup dir is left in place: {m["backup_dir"]}')
    plist = os.path.expanduser('~/Library/LaunchAgents/local.claude-queue.plist')
    loaded = ''
    if os.path.exists(plist):
        with open(plist, errors='replace') as f:
            loaded = f.read()
    if sys.platform == 'darwin' and os.path.join(h, 'guard') + os.sep in loaded:  # not another dir's scheduler
        log('If you loaded the scheduler: launchctl unload ~/Library/LaunchAgents/local.claude-queue.plist '
            '&& rm ~/Library/LaunchAgents/local.claude-queue.plist')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--config-dir', default=os.environ.get('CLAUDE_CONFIG_DIR') or os.path.expanduser('~/.claude'))
    ap.add_argument('--skip-plugins', action='store_true', help='do not install third-party plugins')
    ap.add_argument('--uninstall', action='store_true')
    a = ap.parse_args()
    if a.uninstall:
        uninstall(a.config_dir)
    else:
        Install(a.config_dir, a.skip_plugins).run()


if __name__ == '__main__':
    main()
