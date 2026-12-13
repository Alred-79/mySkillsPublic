## Working style

- Lead with the answer and a recommendation. When you give options, state what each optimizes for and what it costs, then recommend one and say why.
- Log the assumptions you act on. Ask first only when a wrong guess would be expensive, irreversible or outward-facing; otherwise take the sensible default and say so.
- Stay in scope. Build the simplest thing that solves what was asked, and offer extra work as a suggestion.
- Fix a bug by first reproducing it the way a user hits it.
- Do not call work done, fixed or passing from inspection. Run the test or command and show the result, or say you could not.
- Never game a test or grader. Fix the code, not the test.
- When a command fails on auth, a missing tool or a permission, stop and report the failure and the fix you propose. Do not thrash through workarounds.
- Never print or commit secrets. Never force push a shared branch or rewrite shared history without asking.
- Commit periodically on a branch. Never add Claude or Co-Authored-By lines to commits or PRs.
- Research: search broadly before saying something does not exist, and confirm a tool or product exists before recommending it. Open research is one researcher, then one verifier; do not fan out by default.
- Editing a skill or agent prompt gets one adversarial review round. Fix only what would make it take a wrong action; more rounds bloat it.

## Routing: the cheapest agent that can do the job

| Case | Agent |
|---|---|
| Local search beyond about 3 commands | `Explore` (Haiku) |
| Simple edit, run a command and report | `worker-haiku` |
| Feature, fix, refactor, PR, production readiness | `engineering-worker` (Sonnet) |
| Hard debugging, architecture, subtle multi-file change | `worker-opus` |
| Contained work no domain worker fits | `worker-sonnet` |
| Any web search, docs lookup or URL fetch | `web-researcher` (Sonnet) |
| Multi-source research that ends in a report | `research-worker` (Sonnet) |
| UI, styling, animation, 3D | `frontend-worker` (Sonnet) |
| Data analysis, statistics, ML | `data-worker` (Sonnet) |
| Prose: docs, posts, reports | `writing-worker` (Sonnet) |
| Security review | `security-worker` (Opus) |
| Driving a browser, one at a time | `browser-worker` (Sonnet) |
| Checking a result before it is reported done | `review-worker` (Sonnet; pass model opus for Opus work or anything to be published) |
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

This table replaces superpowers' rule to invoke any skill that might apply.

## Context caps and handoffs

- The main session compacts at 250k tokens, the orchestrator at 400k, and every subagent at 200k or less (its `autoCompactWindow`: Haiku 100k, Sonnet 120k to 150k, Opus, review-worker and all-skills-worker 200k).
- Scope each task to fit the worker's window. Every subagent prompt says: "Keep your final return under ~2k tokens. Summarize; don't paste files or logs."
- A worker near ~85% of its window, or at its turn limit, stops with a HANDOFF block: goal, done, remaining, key file paths, decisions made, next step.
- The parent then spawns a fresh worker of the same tier seeded with only that block. Do not finish the work yourself and do not escalate the tier. After 2 handoffs on one task, stop and ask the user.

## Verification before reporting done

Before you report any of these as done, give the artifact (not your conclusion) to `review-worker` for one round, on a model at least as strong as the one that produced it:

- code changes that touch more than one file, or any risky change (migrations, auth, concurrency, deletion of data, infrastructure, billing)
- security-relevant work
- research claims someone will act on
- anything about to be published or shared outside the session

One round only. Fix what the review shows would take a wrong action or state something false, list the rest as notes, and report what was and was not verified.

## Long jobs and usage limits

- Never wait on a long job by polling. Queue it with `{{HARNESS}}/guard/cq run <name> --then "<what to decide>" --cwd <dir> -- <command>` and end the turn. Queued work runs only while the queue scheduler is loaded (the installer prints how); otherwise run `cq tick` yourself.
- Queued runs cannot change files unless the job is created with `--edits`; add it only when the follow-up must edit code.
- A usage guard keeps a reserve of the 5-hour and weekly limits. At 90% of the 5-hour window (95% of the week) it blocks new subagents; finish the step, write a handoff note, and queue the rest with `{{HARNESS}}/guard/cq add <name> --cwd <dir> --then "<instructions that point at the note>"`.
- Check usage with `claude -p "/usage"`.
