# The coding harness

`./install.sh` turns a fresh Claude Code install into this harness. `./uninstall.sh` undoes it.
Both take `--config-dir DIR` (default `$CLAUDE_CONFIG_DIR`, else `~/.claude`). `--skip-plugins` installs without third-party plugins.

## Why an installer, not a plugin

A plugin cannot ship a CLAUDE.md or settings such as `autoCompactWindow`, `statusLine` or user-level hooks.
Plugin agents are namespaced and ignore `hooks`, `permissionMode` and `mcpServers`.
The routing rules, the 400k main-session cap and the usage guard all live in those places, so a script that merges them is the only way to deliver the harness in one step.

## What it changes

Everything is recorded in `<config>/harness/manifest.json`. On the first run, `settings.json` and `CLAUDE.md` are copied to `<config>/backups/harness-<time>/` before anything edits them.

| Where | What |
|---|---|
| `agents/` | 14 workers, the orchestrator and `cheap-agent` from `agents/`, plus agents with frontmatter from skill folders (adversarial-verifier, learn-ledger-examiner, learn-ledger-distiller). A file of yours with the same name is moved to the backup and put back on uninstall. |
| `skills/` | The 12 skills in this repo, without their `evals/` folders, plus the 5 in `third-party/`. |
| `harness/` | Usage guard, routing and rules hooks, `rules/`, the `cq` job queue, `menus.py`, `bin/claude-orchestrator`, `bin/cheap-agent` (low-cost chat, about 3k tokens) with its `cheap-agent-prompt.md`, and a launchd plist for the queue (written, never loaded). |
| `settings.json` | PreToolUse and PostToolUse hooks for the guard and router, SessionStart and SubagentStart hooks that add the rules, a Stop hook that asks once for a wrap-up after a long run, a status line (only if you have none), `autoCompactWindow: 400000`, and `skillOverrides` that list six skills by name only (a setting you already made wins). Your other keys and hooks are kept. |
| `CLAUDE.md` | One marked block holding `harness/rules/shared.md`, the working style that sessions and workers both need. Text outside the block is untouched. |
| Plugins | The plugins in `harness/plugins.json`, installed from their own marketplaces with `claude plugin install`. Failures are reported and skipped. |

After installing, `menus.py` writes a skills menu into each worker, listing only the skills that are actually installed, and adds Playwright or Context7 tools to the workers that use them only when those plugins are present. An agent whose tool list names a missing MCP server can fail to launch, so that list is never written ahead of time.
Run `python3 <config>/harness/menus.py` again after adding or removing skills.

Rerunning `install.sh` updates the files and changes nothing else. Uninstall removes the skills, agents, hooks, status line, rules block and the plugins and marketplaces it added. If nothing else changed, it puts back the original `settings.json` and `CLAUDE.md` byte for byte. The backup folder is kept, and any queued jobs (with their logs and results) are moved into it.

## Who reads which rules

| File | Added by | Read by |
|---|---|---|
| `rules/shared.md` | the block in `CLAUDE.md` | sessions, and workers except `Explore` and `web-researcher` |
| `rules/orchestrator.md` | SessionStart hook | sessions only: routing, which skill when, verification, handoffs, the wrap-up, long jobs |
| `rules/subagent.md` | SubagentStart hook | workers except `Explore` and `web-researcher`: short returns, handoff block, commit and queue rules |

Each agent file holds only what makes that worker different. Claude Code has no built-in subagents file, which is why hooks add the last two.

## Context caps

The main session compacts at 400k tokens, which needs a model whose context window is larger than 400k. `claude-orchestrator` starts a session as the orchestrator agent with `--autocompact 400000`. Subagent windows are set in each worker's frontmatter: Haiku 100k, Sonnet 120k to 150k, Opus, review-worker and all-skills-worker 200k. The agents inside skills (adversarial-verifier, learn-ledger's distiller and examiner) set none, so they get the session's 400k.
An agent's `autoCompactWindow` can only lower the session's window, and it is ignored when the agent runs as the main thread, which is why the orchestrator uses the CLI flag.

## Requirements and limits

- Python 3 and the `claude` CLI on PATH. Without the CLI, plugins are skipped and the menus shrink to match.
- The job queue runs only while its scheduler is loaded. On macOS the installer prints the `launchctl` command; elsewhere, run `cq tick` from cron every 5 minutes. Queue notifications use `osascript` and are skipped where it is missing.
- A queued run without `--edits` gets only Read, Grep, Glob, WebSearch and WebFetch, with no MCP servers, skills or subagents, so allow rules such as `Bash(*)` cannot let it write. With `--edits` it gets your normal tools and allow rules, and file edits in `--cwd` are accepted.
- A job is `done` only if the run ends its reply with `STATUS: DONE`; otherwise it is retried, carried on from its handoff note, or left `blocked` (see `cq list`; `cq retry <name>` runs it again). The queue saves the handoff note from the reply.
- A failed run is put down to the usage limit at most 4 times per job; after that it counts as an attempt. Accounts billed per token have no plan windows, so their jobs start without waiting.
- learn-ledger runs in the main session and is in no worker menu. Its post-commit hooks are opt-in: `python3 <config>/skills/learn-ledger/scripts/ll.py hook install --print`.
- Not tested by the installer's checks: signing in, the launchd scheduler running jobs, live agent spawning and hook firing inside a real session.

## Where each piece comes from

| Piece | Source | Licence |
|---|---|---|
| The 12 skills, agents, harness scripts | This repo | MIT |
| `codebase-design`, `prototype`, `writing-for-agents` | Copied into `third-party/` from mattpocock/skills | MIT |
| `database-migrations`, `browser-qa` | Copied into `third-party/` from affaan-m/everything-claude-code | MIT |
| superpowers | obra/superpowers via anthropics/claude-plugins-official | MIT |
| skill-creator, frontend-design, playwright, context7 | anthropics/claude-plugins-official | Apache-2.0 (marketplace); see each plugin |
| differential-review, insecure-defaults, supply-chain-risk-auditor, static-analysis (semgrep, codeql, sarif-parsing), sharp-edges, agentic-actions-auditor | trailofbits/skills | CC-BY-SA-4.0 |

insecure-defaults 2.0.x ships as a command rather than a skill, so the security-worker menu leaves it out while the command stays available.

### Left out on purpose

- mattpocock-skills (codebase-design, code-review, tdd, diagnosing-bugs and more): the plugin installs whole, and its tdd and diagnosing-bugs duplicate superpowers' test-driven-development and this repo's fix-issue. Add it yourself if you want codebase-design.
- fp-check (Trail of Bits): its Stop and SubagentStop hooks run a model check on every stop of every session.
- understand-anything, taste-skill, gsap-skills, claude-design-skillstack, ui-ux-pro-max, warp, ralph-loop, conductor: not needed by any menu row, or only useful in one terminal or workflow.
- Account-synced skills (deep-research, docx, pptx, xlsx, pdf, browser and computer use): they come with a claude.ai account, not from a public source.
- Career and resume skills: not part of a coding harness.

### Optional companions with an unconfirmed source

Some SKILL.md files mention these as optional references. The harness does not install them, and their exact source or licence is not confirmed here: 3d-web-experience, r3f-best-practices and three-best-practices (probably emalorenzo/three-agent-skills), impeccable (pbakaus/impeccable), emil-design-eng (emilkowalski/skills), humanizer (probably blader/humanizer), code-simplifier, data-scientist, and the analysis-* and data-* skills (nimrodfisher/data-analytics-skills).
productionize mentions a `code-audit` skill for its security step. That skill is not in this repo yet; the harness security-worker and the Trail of Bits skills cover the step.
