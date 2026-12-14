# mySkillsPublic

A harness for Claude Code. One script adds workers, routing, skill menus, a usage guard and a job queue to a plain install. Another script takes them out again.

## What changes after you install it

- **Work goes to the cheapest worker that can do it.** There are 14 workers on Haiku, Sonnet or Opus, each scoped to one kind of job. The session's rules carry the routing table, and a hook sends `general-purpose` calls to a Sonnet worker and moves web lookups off Opus.
- **Each worker sees a short skill menu.** The installer writes into each worker only the skills that fit its job and are actually installed. The worker opens a skill when the task calls for it.
- **Context stays bounded.** Workers compact at 100k to 200k tokens depending on the model. One that nears its limit ends with a handoff block, and a fresh worker of the same tier finishes. The main session compacts at 400k.
- **The session stops before your plan limit does.** At 90% of the 5-hour window or 95% of the week, a guard blocks new workers and asks for a handoff note. The `cq` queue starts a new run from that note after the reset.
- **Results are checked before they are called done.** For multi-file or risky code, security work, research you will act on, and anything you publish, the rules hand the artifact (not the conclusion) to `review-worker` for one round.
- **A long run ends with a wrap-up you can read cold.** After a run that used workers or many tool calls, a Stop hook asks once for a summary: what you asked, the result, the state now, and what needs you.
- **Uninstall puts things back.** Every change is recorded in a manifest. If nothing else touched them, `settings.json` and `CLAUDE.md` come back byte for byte.

## Install

```sh
git clone https://github.com/Alred-79/mySkillsPublic.git
cd mySkillsPublic
./install.sh        # into ~/.claude, or $CLAUDE_CONFIG_DIR if set
./uninstall.sh      # remove what install.sh added
```

Start a new Claude Code session to pick up the changes. Both scripts take `--config-dir DIR`, so you can try the harness in a scratch folder first. `--skip-plugins` leaves out the third-party plugins. Before its first edit, the installer copies your `settings.json` and `CLAUDE.md` to a backup folder.

Queued jobs run only while the queue scheduler is loaded. The installer prints the `launchctl` command for macOS; elsewhere, run `cq tick` from cron every 5 minutes.

## How the pieces fit

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/flow-dark.svg">
  <img src="docs/assets/flow-light.svg" width="100%" alt="One request moving through the harness. The main session routes it to the cheapest worker that fits (Haiku, Sonnet or Opus, each with its own skill menu and context cap). The result goes to review-worker, then a Stop hook asks for a wrap-up. Underneath, a usage guard checks every tool call. Near the limit it blocks new workers, a handoff note is written, and after the reset the cq queue starts a new run from that note.">
</picture>

Everything plugs into files and hooks Claude Code already reads. The rules are split so each side carries only what it needs: a marked block in `CLAUDE.md` for both, a SessionStart hook for the session, and a SubagentStart hook for workers.

| Piece | Lives in | Does |
|---|---|---|
| Session rules | `harness/rules/orchestrator.md` | Routing table, which skill when, what needs review, wrap-up format, long jobs |
| Worker rules | `harness/rules/subagent.md` | Short returns, the handoff block, commit and queue rules |
| Workers | `agents/` | One file per worker, with its model and context cap |
| Skill menus | `harness/menus.py` | Writes installed skills into each worker. Rerun it after adding skills |
| Router | `harness/guard/route.py` | Hook on agent and web calls |
| Usage guard | `harness/guard/guard.py` | Hook around every tool call. Reads `claude -p /usage`, which makes no model call |
| Job queue | `harness/guard/cq` | Waits for a command or the reset without using Claude, then starts a run |
| Wrap-up | `harness/guard/wrapup.py` | Stop hook that asks once, after the run is over |
| Big jobs | `harness/bin/claude-orchestrator` | Written at install. Starts a session as the orchestrator agent |

Every file the installer touches, and why this is an installer and not a plugin: [docs/HARNESS.md](docs/HARNESS.md).

## Skills

The harness installs the 12 skills written in this repo, 5 more copied into [third-party/](third-party/), and plugins from superpowers, Trail of Bits and Anthropic. Playwright and Context7 add tools to the workers that use them.

- Which worker gets which skill, and when the main session loads one: [docs/SKILLS.md](docs/SKILLS.md)
- What each skill in this repo does, and how to install one on its own: [docs/REPO-SKILLS.md](docs/REPO-SKILLS.md)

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
