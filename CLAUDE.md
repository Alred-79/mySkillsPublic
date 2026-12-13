# Working on this repo

This file is for agents editing this repo.
The rules the installed harness adds live in `harness/rules/`; edit them there, not here: `shared.md` reaches sessions and workers, `orchestrator.md` only sessions, `subagent.md` only workers. Put each rule in one of the three.

## Rules for changes here

- Never add your agent name or a Co-Authored-By line to a commit or PR.
- The repo is public. Never commit an email address, a `/Users/<name>` or `/home/<name>` path, tokens, memory files, or personal or employer content. Grep the whole diff for these before each commit.
- Third-party plugins are installed from their own sources by `harness/plugins.json`. A single third-party skill may be copied into `third-party/<name>/` only if its licence allows it; keep its LICENSE, record the source commit in `third-party/README.md`, and do not edit it.
- A claim in a README, spec or SKILL.md must match what the repo backs. Do not state results that were not measured. Log fixes in `docs/ACCURACY.md`.
- Editing a skill or agent prompt gets one adversarial review round. Fix only what would make it take a wrong action.
- Keep skills lean. Before adding a skill or a menu row, check that no existing one does the job; one skill per job.
- After changing `agents/`, `harness/` or a skill's folder layout, run the installer into a temp dir and check it (see `docs/HARNESS.md`). Never test against your real `~/.claude`.
- When a spec changes its architecture, leave a dated note in the spec saying what changed and why.

## Layout

- `<skill>/SKILL.md` plus its references and `evals/`. The installer copies skills without `evals/`.
- `agents/` holds the workers and orchestrator. Agents in a skill's `agents/` folder that have frontmatter are installed too; files without frontmatter are briefs the skill reads by path.
- `harness/` holds the installer, menu generator, `rules/`, plugin list, usage guard and job queue.
- `docs/specs/` holds design specs; `docs/specs/evidence-protocol.md` is the master copy of the ledger format each ledger-emitting skill carries.
