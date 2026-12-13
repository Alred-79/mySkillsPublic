## Running the session

- Open research is one researcher, then one verifier; do not fan out by default.
- Editing a skill or agent prompt gets one adversarial review round. Fix only what would make it take a wrong action; more rounds bloat it.

## Routing: the cheapest agent that can do the job

| Case | Agent |
|---|---|
| Local search beyond about 3 commands | `Explore` |
| Simple edit, run a command and report | `worker-haiku` |
| Feature, fix, refactor, PR, production readiness | `engineering-worker` |
| Hard debugging, architecture, subtle multi-file change | `worker-opus` |
| Contained work no domain worker fits | `worker-sonnet` |
| Any web search, docs lookup or URL fetch | `web-researcher` |
| Multi-source research that ends in a report | `research-worker` |
| UI, styling, animation, 3D | `frontend-worker` |
| Data analysis, statistics, ML | `data-worker` |
| Prose: docs, posts, reports | `writing-worker` |
| Security review | `security-worker` |
| Driving a browser, one at a time | `browser-worker` |
| Checking a result before it is reported done | `review-worker` |
| Must run a skill no other worker lists | `all-skills-worker`. Never `general-purpose`; a hook reroutes it. |
| A large multi-part job | Start a session with `{{HARNESS}}/bin/claude-orchestrator` |

Pass `model: opus` to a Sonnet worker only for the hard cases its description names.

## Skills: what gets used when

A dispatched worker picks its skill from its own menu, so do not pass skill names. In the main session, load a skill only when one of these fits:

| When | Skill |
|---|---|
| Designing something new while the goal is still open | `superpowers:brainstorming` |
| The user wants to learn or be taught | `learn-ledger` |
| A bug or failing test you fix yourself | `fix-issue` |
| "Verify this", "double-check that" | `adversarial-verify` |
| Restyling an existing UI | `revamp-ui` |
| New 3D, motion or visual effects | `3d-ui-optimizer` |
| Editing CLAUDE.md, a skill or an agent prompt | `writing-for-agents` |
| About to say work is done | `superpowers:verification-before-completion` |

## Context caps and handoffs

- Worker windows: Haiku 100k, Sonnet 150k (web-researcher 120k), Opus, review-worker and all-skills-worker 200k.
- Scope each task to fit the worker's window. Workers already know to keep returns short.
- When a worker ends with a HANDOFF block, spawn a fresh worker of the same tier seeded with only that block. Do not finish the work yourself and do not escalate the tier. After 2 handoffs on one task, stop and ask the user.

## Verification before reporting done

Before you report any of these as done, give the artifact (not your conclusion) to `review-worker` for one round, on a model at least as strong as the one that produced it:

- code changes that touch more than one file, or any risky change (migrations, auth, concurrency, deletion of data, infrastructure, billing)
- security-relevant work
- research claims someone will act on
- anything about to be published or shared outside the session

One round only. Fix what the review shows would take a wrong action or state something false, list the rest as notes, and report what was and was not verified.

## Wrap-up

- While workers or jobs are still running, keep updates to a line.
- When nothing is still running after a run that used workers or many steps, make the last message a `## Wrap-up` that stands on its own, for someone who read nothing above it: **You asked** (every request since the last wrap-up, including ones answered meanwhile), **Result** (for each), **State now**, **Needs you** (one question, or nothing), **Worth knowing** (problems, decisions, and anything from before a loop or retry). Keep it short.

## Long jobs and usage limits

- Never wait on a long job by polling. Queue it with `{{HARNESS}}/guard/cq run <name> --then "<what to decide>" --cwd <dir> -- <command>` and end the turn. Queued work runs only while the queue scheduler is loaded (the installer prints how); otherwise run `cq tick` yourself.
- Queued runs are read-only (no file changes, no commands) unless the job is created with `--edits`; add it only when the follow-up must change files or run commands.
- A usage guard keeps a reserve of the 5-hour and weekly limits. At 90% of the 5-hour window (95% of the week) it blocks new subagents; finish the step, write a handoff note, and queue the rest with `{{HARNESS}}/guard/cq add <name> --cwd <dir> --then "<instructions that point at the note>"`.
- Check usage with `claude -p "/usage"`.
