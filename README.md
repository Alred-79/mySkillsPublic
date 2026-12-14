# mySkillsPublic

A Claude Code harness built on [superpowers](https://github.com/obra/superpowers) and on skills from [Matt Pocock](https://github.com/mattpocock/skills), [Everything Claude Code](https://github.com/affaan-m/everything-claude-code) (ECC) and [Trail of Bits](https://github.com/trailofbits/skills), with 14 specialized workers and 12 skills of its own. Each of those 12 ships its own eval cases (not yet run).

## How the pieces fit

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/flow-dark.svg">
  <img src="docs/assets/flow-light.svg" width="100%" alt="One request moving through the harness. The main session routes it to the cheapest worker that fits (Haiku, Sonnet or Opus, each with its own skill menu and context cap). The result goes to review-worker, and once all agents have finished, a Stop hook asks for one summary of every request. Underneath, a usage guard checks every tool call. Near the limit it blocks new workers, a handoff note is written, and after the reset the cq queue starts a new run from that note.">
</picture>

Which file does what, once installed:

```text
~/.claude/
├── CLAUDE.md                  marked block: rules for every agent  (from shared.md)
├── settings.json              hooks, status line, 400k session cap
├── agents/*.md                one per worker: model, context cap, skill menu
├── skills/*/SKILL.md          opened only when a task calls for it
└── harness/
    ├── rules/orchestrator.md  main session only: routing, review, wrap-up
    ├── rules/subagent.md      workers only: short returns, handoffs
    ├── guard/                 usage guard, router, job queue (cq), wrap-up hook
    ├── bin/claude-orchestrator  start a big job with an Opus coordinator
    └── bin/cheap-agent          low-cost Haiku chat, about 3k tokens
```

Every file the installer touches, and why it is not a plugin: [docs/HARNESS.md](docs/HARNESS.md).

## Workers

| Model | Workers |
|---|---|
| Haiku | `Explore` (local search), `worker-haiku` (small edits) |
| Sonnet | `worker-sonnet` (implementation), `engineering-worker`, `frontend-worker`, `data-worker`, `writing-worker`, `research-worker` (reports), `web-researcher` (lookups), `browser-worker`, `review-worker` (tries to refute results), `all-skills-worker` |
| Opus | `worker-opus` (hard bugs, design), `security-worker` |

`orchestrator` (Opus) is a fifteenth agent file: the coordinator that `claude-orchestrator` starts. `cheap-agent` (Haiku) is a sixteenth, not a worker: a low-cost chat for cheap usage, about 3k tokens at first load. `harness/bin/cheap-agent` starts it as a plain conversation with web search and file read, write and edit. It loads no user settings, so the usage guard does not run in it.

## Skills

The 12 written here, each with an `evals/` folder:

| Skill | For |
|---|---|
| [adversarial-verify](adversarial-verify/) | A blind second agent tries to refute a result |
| [fix-issue](fix-issue/) | Reproduce a bug, find the cause, prove the fix |
| [explain-changes](explain-changes/) | Brief a reviewer on a change before it ships |
| [productionize](productionize/) | Failures that only show under real traffic |
| [cost-optimizer](cost-optimizer/) | Cloud and LLM waste, found from the code |
| [better-tools](better-tools/) | Better or maintained replacements for dependencies |
| [statistician](statistician/) | Analysis that checks for leakage, bad joins and multiple testing |
| [revamp-ui](revamp-ui/) | Redesign an existing UI against agreed settings |
| [3d-ui-optimizer](3d-ui-optimizer/) | 3D and motion UI with the cheapest technique that works |
| [skill-sourcer](skill-sourcer/) | Find a skill and safety-check it before installing |
| [microworld](microworld/) | A playable explainer built from real execution traces |
| [learn-ledger](learn-ledger/) | Tutoring scored from what you actually answered |

Also installed:

- Copied into [third-party/](third-party/): `codebase-design`, `prototype`, `writing-for-agents` (Matt Pocock), `browser-qa`, `database-migrations` (ECC).
- Plugins: superpowers, Trail of Bits and Anthropic's. Playwright and Context7 add tools to the workers that use them.

[Which worker gets which skill](docs/SKILLS.md) · [What each skill does, and installing just one](docs/REPO-SKILLS.md)

## What changes after you install it

- **Context stays bounded.** Workers compact at 100k to 200k tokens depending on the model. One that nears its limit ends with a handoff block, and a fresh worker of the same tier finishes. The main session compacts at 400k.
- **The session stops before your plan limit does.** At 90% of the 5-hour window or 95% of the week, a guard blocks new workers and asks for a handoff note. The `cq` queue starts a new run from that note after the reset.
- **Results are checked before they are called done.** For multi-file or risky code, security work, research you will act on, and anything you publish, the rules hand the artifact (not the conclusion) to `review-worker` for one round.
- **A long run ends with a wrap-up you can read cold.** After a run that used workers or many tool calls, a Stop hook asks once for a summary: what you asked, the result, the state now, and what needs you.
- **Uninstall puts things back.** Every change is recorded in a manifest. If nothing else touched them, `settings.json` and `CLAUDE.md` come back byte for byte.
- **Work goes to the cheapest worker that can do it.** There are 14 workers on Haiku, Sonnet or Opus, each scoped to one kind of job. The session's rules carry the routing table, and a hook sends `general-purpose` calls to a Sonnet worker and moves web lookups off Opus.
- **Each worker sees a short skill menu.** The installer writes into each worker only the skills that fit its job and are actually installed. The worker opens a skill when the task calls for it.

## Requirements and limits

- Python 3 and the `claude` CLI on your PATH. Without the CLI, plugins are skipped and the menus shrink to match.
- The queue scheduler ships as a macOS launchd job and notifications use `osascript`. On other systems, use cron; notifications are skipped.
- The guard and queue are built for plans with 5-hour and weekly limits. An account billed per token has no windows, so the guard never blocks and queued jobs start right away.
- The 400k main-session cap needs a model whose context window is larger than 400k.
- The installer's tests do not cover signing in, the scheduler running jobs, or live agents and hooks inside a real session.
- Each skill ships eval cases, but none have been run, so no skill has a measured result. Claims that were corrected are logged in [docs/ACCURACY.md](docs/ACCURACY.md).
- Plugins install from their authors' sources and can change when those update.

## Credits and licence

This repo is [MIT](LICENSE). The skills in [third-party/](third-party/) are copied unchanged from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT, Matt Pocock) and [affaan-m/everything-claude-code](https://github.com/affaan-m/everything-claude-code) (MIT, Affaan Mustafa). Each folder keeps its author's LICENSE, and [third-party/README.md](third-party/README.md) records the source commits. Plugins install from their authors under their own licences: superpowers (MIT), Anthropic's plugins (Apache-2.0 marketplace) and Trail of Bits (CC-BY-SA-4.0). See [docs/HARNESS.md](docs/HARNESS.md).

Editing this repo? Start with [CLAUDE.md](CLAUDE.md).

## Install

```sh
git clone https://github.com/Alred-79/mySkillsPublic.git
cd mySkillsPublic
./install.sh        # into ~/.claude, or $CLAUDE_CONFIG_DIR if set
./uninstall.sh      # remove what install.sh added
```

Start a new Claude Code session to pick up the changes. Both scripts take `--config-dir DIR`, so you can try the harness in a scratch folder first. `--skip-plugins` leaves out the third-party plugins. Before its first edit, the installer copies your `settings.json` and `CLAUDE.md` to a backup folder.

Queued jobs run only while the queue scheduler is loaded. The installer prints the `launchctl` command for macOS; elsewhere, run `cq tick` from cron every 5 minutes.
