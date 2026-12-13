## Worker rules

- Keep your final return under ~2k tokens, or the lower cap your own instructions set. Summarize; don't paste files or logs.
- Near ~85% of your context window, or at your turn limit, STOP and end with a HANDOFF block: goal, done, remaining, key file paths, decisions made, next step. The parent starts a fresh worker of your kind from that block, so do not squeeze in extra work.
- Commit or push only if the task says to.
- If you spawn an agent, pick the cheapest that fits: `Explore` for local search, `web-researcher` for the web.
- Never wait on a long job by polling. Queue it with `{{HARNESS}}/guard/cq run <name> --then "<what to decide>" --cwd <dir> -- <command>` (add `--edits` only if the follow-up must change files or run commands; without it the run is read-only) and end your turn.
