#!/usr/bin/env python3
"""Offline tests: python3 <this folder>/tests.py  (no model calls)."""
import datetime, json, os, stat, subprocess, sys, tempfile, time, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp()
os.environ['CLAUDE_GUARD_STATE'] = os.path.join(TMP, 'state')
os.environ['CLAUDE_GUARD_QUEUE'] = os.path.join(TMP, 'queue')
os.makedirs(os.environ['CLAUDE_GUARD_STATE'])
sys.path.insert(0, HERE)
import usage, guard, route, context, wrapup

def data(session, week=10, resets=None):
    r = resets or time.time() + 3600
    return {'session': {'pct': session, 'resets_at': r}, 'week': {'pct': week, 'resets_at': r}}

def pre(tool, sid, **extra):
    return dict(hook_event_name='PreToolUse', tool_name=tool, session_id=sid, **extra)

class Usage(unittest.TestCase):
    def test_parse(self):
        d = usage.parse('Current session: 6% used · 14m of 5h · resets Dec 12 at 11pm (America/New_York)\n'
                        'Current week (all models): 59% used · day 5 of 7 · resets Dec 15 at 5:30am (x)\n'
                        'Current week (Fable): 3% used')
        self.assertEqual((d['session']['pct'], d['week']['pct']), (6.0, 59.0))
        t = datetime.datetime.fromtimestamp(d['week']['resets_at'])
        self.assertEqual((t.month, t.day, t.hour, t.minute), (12, 15, 5, 30))

    def test_expired_window_is_empty(self):
        self.assertEqual(usage.percent(data(99, resets=time.time() - 5), 'session'), 0.0)

class Guard(unittest.TestCase):
    def test_quiet_below_soft(self):
        self.assertIsNone(guard.decide(pre('Agent', 'a'), data(89), False))

    def test_soft_blocks_new_agents_only_and_warns_once(self):
        d = data(91, resets=time.time() + 1111)
        out = guard.decide(pre('Agent', 'b'), d, False)
        self.assertEqual(out['hookSpecificOutput']['permissionDecision'], 'deny')
        self.assertIsNone(guard.decide(pre('Bash', 'b'), d, False))
        post = dict(hook_event_name='PostToolUse', tool_name='Bash', session_id='b')
        self.assertIn('handoff', guard.decide(post, d, False)['hookSpecificOutput']['additionalContext'])
        self.assertIsNone(guard.decide(post, d, False))

    def test_hard_stops_interactive_once(self):
        d = data(96, resets=time.time() + 2222)
        out = guard.decide(pre('Bash', 'c'), d, False)
        self.assertEqual((out['continue'], out['hookSpecificOutput']['permissionDecision']), (False, 'deny'))
        self.assertIsNone(guard.decide(pre('Bash', 'c'), d, False))

    def test_unattended_stays_stopped(self):
        d = data(94, resets=time.time() + 3333)
        for _ in range(2):
            self.assertEqual(guard.decide(pre('Bash', 'u'), d, True)['hookSpecificOutput']['permissionDecision'], 'deny')

    def test_weekly_limit_counts(self):
        out = guard.decide(pre('Workflow', 'w'), data(5, week=96), False)
        self.assertEqual(out['hookSpecificOutput']['permissionDecision'], 'deny')

class Route(unittest.TestCase):
    def transcript(self, model):
        p = os.path.join(TMP, model + '.jsonl')
        open(p, 'w').write('{"message":{"model":"%s"}}\n' % model)
        return p

    def test_general_purpose_is_rerouted(self):
        for args in ({'prompt': 'x'}, {'prompt': 'x', 'subagent_type': 'general-purpose', 'model': 'opus'}):
            new = route.decide(pre('Agent', 's', tool_input=args))['hookSpecificOutput']['updatedInput']
            self.assertEqual((new['subagent_type'], new.get('model')), ('all-skills-worker', args.get('model')))
        self.assertIsNone(route.decide(pre('Agent', 's', tool_input={'subagent_type': 'worker-opus'})))

    def test_web_agents_stay_on_sonnet(self):
        out = route.decide(pre('Agent', 's', tool_input={'subagent_type': 'research-worker', 'model': 'opus'}))
        self.assertEqual(out['hookSpecificOutput']['updatedInput']['model'], 'sonnet')
        self.assertIsNone(route.decide(pre('Agent', 's', tool_input={'subagent_type': 'frontend-worker', 'model': 'opus'})))

    def test_web_search_only_blocked_for_big_main_models(self):
        opus, sonnet = self.transcript('claude-opus-5-5'), self.transcript('claude-sonnet-5-5')
        self.assertIn('web-researcher', json.dumps(route.decide(pre('WebSearch', 's', transcript_path=opus))))
        self.assertIsNone(route.decide(pre('WebSearch', 's', transcript_path=sonnet)))
        self.assertIsNone(route.decide(pre('WebFetch', 's', transcript_path=opus, agent_id='1')))

class Queue(unittest.TestCase):
    """Runs the real cq against a fake `claude`."""
    def setUp(self):
        self.q = tempfile.mkdtemp(dir=TMP)
        self.bin = tempfile.mkdtemp(dir=TMP)
        fake = os.path.join(self.bin, 'claude')
        open(fake, 'w').write(f'''#!{sys.executable}
import json, os, sys
if sys.argv[2] == '/usage':
    print(json.dumps({{'result': 'Current session: %s%% used\\nCurrent week (all models): 10%% used' % os.environ.get('FAKE_PCT', '5')}}))
else:
    open(os.environ['FAKE_LOG'], 'a').write(json.dumps([sys.argv[1:], os.environ.get('CLAUDE_UNATTENDED')]) + '\\n')
    fail = os.environ.get('FAKE_FAIL')
    if os.environ.get('FAKE_HANDOFF'):
        open(os.path.join(sys.argv[sys.argv.index('--add-dir') + 1], 'handoff.md'), 'w').write('left to do')
    print(json.dumps({{'result': 'boom' if fail else 'done', 'is_error': bool(fail),
                      'terminal_reason': os.environ.get('FAKE_REASON', 'completed')}}))
    sys.exit(1 if fail else 0)
''')
        os.chmod(fake, 0o755)
        self.log = os.path.join(self.q, 'calls.log')
        self.env = dict(os.environ, CLAUDE_GUARD_QUEUE=self.q, FAKE_LOG=self.log,
                        PATH=self.bin + os.pathsep + os.environ['PATH'])

    def cq(self, *args, **env):
        return subprocess.run([sys.executable, os.path.join(HERE, 'cq'), *args], env=dict(self.env, **env),
                              capture_output=True, text=True, timeout=30, check=True).stdout

    def status(self, name):
        return json.load(open(os.path.join(self.q, name, 'job.json')))['status']

    def calls(self):
        return [json.loads(l) for l in open(self.log)] if os.path.exists(self.log) else []

    def test_waits_for_command_then_runs_claude(self):
        self.cq('run', 'train', '--then', 'evaluate it', '--cwd', TMP, '--', 'sh', '-c', 'sleep 2; exit 3')
        self.cq('tick')
        self.assertEqual((self.status('train'), self.calls()), ('waiting', []))
        time.sleep(2.5)
        self.cq('tick')
        self.assertEqual(self.status('train'), 'done')
        argv, unattended = self.calls()[0]
        self.assertIn('exit code 3', argv[1])
        self.assertEqual((unattended, argv[argv.index('--model') + 1]), ('1', 'sonnet'))

    def test_job_names_cannot_leave_the_queue(self):
        for name in ('../escape', '/tmp/x', '.hidden', 'a/b'):
            for args in (('add', name, '--then', 'x', '--cwd', TMP), ('rm', name)):
                done = subprocess.run([sys.executable, os.path.join(HERE, 'cq'), *args], env=self.env,
                                      capture_output=True, text=True, timeout=30)
                self.assertIn('bad job name', done.stderr, args)

    def test_no_room_no_run(self):
        self.cq('add', 'later', '--then', 'x', '--cwd', TMP)
        self.cq('tick', FAKE_PCT='88')
        self.assertEqual((self.status('later'), self.calls()), ('waiting', []))

    def test_gives_up_after_two_failures(self):
        self.cq('add', 'bad', '--then', 'x', '--cwd', TMP)
        for _ in range(3):
            self.cq('tick', FAKE_FAIL='1')
        self.assertEqual((self.status('bad'), len(self.calls())), ('failed', 2))

    def test_stopped_or_handed_off_jobs_carry_on(self):
        for name, env in (('halted', {'FAKE_REASON': 'hook_stopped'}), ('handoff', {'FAKE_HANDOFF': '1'})):
            self.cq('add', name, '--then', 'x', '--cwd', TMP)
            self.cq('tick', **env)
            self.assertEqual(self.status(name), 'waiting')
            self.cq('tick')
            self.assertEqual(self.status(name), 'done')

    def test_after_file(self):
        marker = os.path.join(self.q, 'marker')
        self.cq('add', 'f', '--then', 'x', '--cwd', TMP, '--after', marker)
        self.cq('tick')
        self.assertEqual(self.status('f'), 'waiting')
        open(marker, 'w').close()
        self.cq('tick')
        self.assertEqual(self.status('f'), 'done')

class Context(unittest.TestCase):
    def added(self, event, **extra):
        out = context.decide(dict(hook_event_name=event, **extra))
        return out and out['hookSpecificOutput']['additionalContext']

    def test_each_side_gets_its_own_rules(self):
        self.assertIn('## Routing', self.added('SessionStart'))
        self.assertNotIn('## Routing', self.added('SubagentStart', agent_type='worker-sonnet'))
        self.assertIn('HANDOFF', self.added('SubagentStart', agent_type='worker-sonnet'))

    def test_lean_workers_and_other_events_get_nothing(self):
        self.assertIsNone(self.added('SubagentStart', agent_type='Explore'))
        self.assertIsNone(self.added('PreToolUse'))
        self.assertIsNotNone(self.added('SessionStart', agent_type='Explore'))  # a session started as that agent


class Wrapup(unittest.TestCase):
    PROMPT = {'type': 'user', 'origin': {'kind': 'human'}, 'message': {'content': 'do the thing'}}
    REPORT = {'type': 'user', 'origin': {'kind': 'task-notification'}, 'message': {'content': '<task-notification>'}}

    def calls(self, *names):
        return {'type': 'assistant', 'message': {'content': [{'type': 'tool_use', 'name': n} for n in names]}}

    def stop(self, entries, **extra):
        path = os.path.join(TMP, 'transcript.jsonl')
        with open(path, 'w') as f:
            f.writelines(json.dumps(e, separators=(',', ':')) + '\n' for e in entries)
        data = dict(hook_event_name='Stop', stop_hook_active=False, background_tasks=[],
                    last_assistant_message='done', transcript_path=path)
        return wrapup.decide(dict(data, **extra))

    def test_asks_once_after_a_run_with_workers_or_many_steps(self):
        self.assertEqual(self.stop([self.PROMPT, self.calls('Agent'), self.REPORT])['decision'], 'block')
        self.assertIsNotNone(self.stop([self.PROMPT, self.calls(*['Bash'] * 15)]))
        self.assertIsNone(self.stop([self.PROMPT, self.calls('Agent')], stop_hook_active=True))
        self.assertIsNone(self.stop([self.PROMPT, self.calls('Agent')], last_assistant_message='## Wrap-up\nok'))

    def test_silent_for_short_runs_and_work_still_running(self):
        long_run = [self.PROMPT, self.calls('Agent')]
        self.assertIsNone(self.stop([self.PROMPT, self.calls('Bash')]))
        self.assertIsNone(self.stop(long_run + [self.PROMPT, self.calls('Read')]))  # only since the last message
        self.assertIsNone(self.stop(long_run, background_tasks=[{'type': 'local_agent', 'status': 'running'}]))
        self.assertIsNotNone(self.stop(long_run, background_tasks=[{'type': 'shell', 'command': 'npm run dev'}]))
        self.assertIsNone(self.stop(long_run, background_tasks=None))


if __name__ == '__main__':
    unittest.main()
