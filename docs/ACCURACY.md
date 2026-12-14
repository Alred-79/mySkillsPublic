# Accuracy log

Claims in this repo that did not match what it backs, and what was done. Audited 2026-12-12 on branch harness-installer.

| File | Claim | Reality | Fix |
|---|---|---|---|
| productionize/evals/fixtures/orders-service/** (13 src, k8s, migration files; package.json) | Fixture supports a blind baseline eval | Comments spelled out every violation, decoy and control with check IDs | Stripped; kept neutral facts needed to find V9, V10, V12 |
| productionize/.../src/flags.js | NEW_SETTLEMENT_ENABLED is a live flag (decoy) | Expiry 2026-09-01 was already past | Expiry set to 2028-09-01 |
| fix-issue/evals/fixtures/checkout/* (5 files) | Blind eval | BUG comment, red-herring docstring, README named the answer | Stripped or rewritten |
| explain-changes/evals/fixtures/{checkout,logfix}/* (6 files) | Blind eval | Docstrings and READMEs stated answers or decoys | Neutralized |
| better-tools/evals/fixtures/polyglot-app/* (7 files) | Blind eval | README pointed at expected.md; files had seeded comments | Neutralized |
| cost-optimizer/evals/fixtures/** (7 files) | Blind eval | VIOLATION/DECOY/MUST-NOT-CUT comments | Stripped |
| cost-optimizer, productionize descriptions; README | Route security review to code-audit | No code-audit skill ships here or in the harness | Descriptions and README no longer name it (audit 2026-12-12, branch audit-fixes) |
| harness/rules.md, docs/HARNESS.md | Sonnet workers compact at 120k to 150k | all-skills-worker (Sonnet) is set to 200k | all-skills-worker named with the 200k agents |
| harness/guard/statusline.py | Caches usage for the guard | The file it wrote was never read | Write removed |
| install.py menus message | insecure-defaults "not installed" | The plugin is installed; 2.0.x ships a command, not a skill | Message says no skill by that name |
| adversarial-verify/evals/fixtures/{rate_limiter.diff,rollout-plan.md,research-answer.md} | Blind eval; diff applies | PLANTED/control annotations; diff hunk header was corrupt | Stripped; header recomputed; applies and compiles |
| adversarial-verify/evals/{expected.md,evals.json} | Python 3.14 is latest | 3.15.0 released 2026-10-09 | Updated |
| adversarial-verify/SKILL.md | Verifier agent is "read-only"; general-purpose fallback is "identical" | Bash can write; general-purpose has edit tools | Reworded |
| adversarial-verify/SKILL.md, docs/specs/adversarial-verify.md | Named agent is usable from the skill folder | Claude Code does not auto-discover it there | Install step added |
| docs/specs/adversarial-verify.md | Optional cross-model verifier (older note confirmed) | Not implemented; agent is model: inherit | Stated as idea only |
| docs/specs/adversarial-verify.md | "Full comparison in the research notes of this repo's history" | No such notes | Removed |
| docs/specs/{adversarial-verify,better-tools,cost-optimizer,fix-issue,productionize,explain-changes}.md | "approved design, pre-implementation" or equivalent | Skills exist; no result files committed | Status lines corrected |
| better-tools/SKILL.md, references/guardrails.md, spec | arXiv 2605.17062 v1 figures (127 names, 53 registrable); 25-38% "not confirmed" | v4: 3.6-5.0%, 104 names, no registrable figure; 25-38% is confirmed (arXiv 2406.09834) | Updated |
| better-tools/SKILL.md | "it works today" | No committed results | "evals specified, no results committed" |
| docs/specs/better-tools.md | Demoted-rule wording; baselines "fail" | Contradicted SKILL.md; unmeasured | Rule fixed to suppress; softened to expected |
| cost-optimizer/SKILL.md, references/cost-checks.md, spec | Perf-bug F1 0.066 vs 0.847 (arXiv 2606.15689) | That is overall review F1; perf recall is 0% for four of five models, 4.5% for the fifth | Corrected, id added |
| cost-optimizer (same files), pricing-notes.md | BigQuery 80-95%; Class B incidents; "always attribute source" | No source recorded | Softened; do not quote until cited |
| fix-issue/agents/hypothesis-investigator.md | "No edits to source" | Same file allows temporary probes | Clarified |
| docs/specs/fix-issue.md | "Nothing ships"; reference to a locally installed skill; agent auto-discovery implied | Unbacked or author-local | Softened/removed |
| productionize/SKILL.md, references/blindspots.md, spec | Agents "ignore explicit logging instructions 67% of the time" (arXiv 2604.09409) | 67% is 10 of 15 issue-description instructions; 58.4% of 77 repos for less logging | Reworded |
| productionize/SKILL.md | Hands off to code-audit | Not in this repo | Noted |
| docs/specs/evidence-protocol.md | "No public skills repo ships eval fixtures"; "installed skill-creator harness" | Unbacked universal; harness is not in this repo | Softened |
| docs/specs/statistician.md | "approved design, pre-implementation" | Fully implemented | Status rewritten; no committed benchmark results |
| docs/specs/statistician.md | 5-8 task benchmark; repo-level shared runner harness | 3 eval cases (7 trap fixtures); no runner committed | Reworded, "specified, not yet run" |
| statistician SKILL.md, gates/phase-4.md, spec | adversarial-verify has a "reproduce-from-plan" packet type | adversarial-verify defines no such type | "a reproduce-from-plan packet" |
| docs/specs/microworld.md | pre-implementation; scripts/microworld.py, assets/template, assets/demo | None of those files exist | Status and file list fixed; trust layer described as protocol only |
| docs/specs/microworld.md | trigger evals in evidence-protocol | No microworld trigger-evals.json | Stated |
| microworld SKILL.md, references/reference-implementation.md | "proven reference implementation", verify subcommand | Prototype code not committed; no runtime | Softened |
| docs/specs/revamp-ui.md | pre-implementation; deterministic scripts; 15+ before-state bank; external PR win rate reads as own result | Implemented; no scripts; one fixture; no results | Fixed |
| learn-ledger/evals/expected.md | 59 script tests | 67 (ran, all pass) | 67 |
| learn-ledger expected.md, spec | smoke run passed | Run output not committed | Said so |
| learn-ledger SKILL.md, spec | examiner/distiller dispatched as agents | Agent files nested in a skill folder are not auto-discovered | Stated fallback condition |
| 3d-ui-optimizer SKILL.md | revamp-ui "can route its craft here" | revamp-ui never mentions 3d-ui-optimizer (it requires 3d-web-experience etc.) | Clause removed (frontmatter description) |
| 3d-ui-optimizer SKILL.md | capture shoots "a no-WebGL launch" across viewports | capture.mjs runs no-WebGL on desktop only | "desktop no-WebGL launch" |
| docs/specs/3d-ui-optimizer.md, evals/expected.md | "has actually been run" / "Verified" with vite and capture.mjs | No pages, shots, or logs committed | Said outputs are not committed |
| skill-sourcer SKILL.md | Title "Skill prospector" | Skill is skill-sourcer | Renamed |
| skill-sourcer SKILL.md | Default mode "needs no external tooling" | `npx skills find` needs Node; GitHub code search needs auth | Stated |
| skill-sourcer SKILL.md, spec | "rigor the incumbents lack"; "no finder anywhere" runs candidates | Unverifiable absolute | Scoped to the 2026-07 review |
| docs/specs/skill-sourcer.md | "approved design, pre-implementation" | SKILL.md, references, evals exist; trial is protocol only | Status rewritten; no committed results |
| docs/specs/skill-sourcer.md | Name "MUST be collision-checked before publishing" (pending) | Published; no check recorded | Said none recorded |
| docs/specs/skill-sourcer.md | trial.md has repo task extraction and three lenses | Synthetic task, two lenses | Fixed |
| skill-sourcer evals.json, expected.md | "a periodic live smoke test asserts" calls fire | No smoke test committed | "specified but not committed" |
| skill-sourcer evals/fixtures | Model-under-test workspace | Answer keys everywhere (FIXTURE NOTE comments, pool README table, snapshot "gate should act on", target README, SQL comments) | Stripped, neutral facts kept |
| docs/specs/evidence-protocol.md, 9 SKILL.md files | Skills cite `evidence-protocol.md` as a file beside them | 9 skill folders had no copy, so an installed skill pointed at nothing | Copied the master spec into 3d-ui-optimizer, better-tools, cost-optimizer, fix-issue, microworld, productionize, revamp-ui, skill-sourcer, statistician |
| 7 evals/evals.json files | Evals follow the evidence protocol | They used an `assertions` key; the protocol names it `expectations` | Renamed the key; no code reads it |
| revamp-ui/SKILL.md | 3d-web-experience and the three/r3f skills are REQUIRED for 3D | They are third-party and optional; 3d-ui-optimizer (this repo) owns 3D | revamp-ui now hands 3D and motion to 3d-ui-optimizer; the others are extra references where installed |
| adversarial-verify/SKILL.md | Fallback verifier is a general-purpose subagent | That lands on the largest worker and says nothing about strength | Prefers review-worker; verifier must be at least as strong as the producer |
| README.md (12 rows from audit B) | Plugin install, "as proof", baseline retirement, primary-source checks, act without re-checking, paired trial, microworld runtime, never-hallucinated packages | See audit B | Each sentence rewritten to what the repo backs; install section documents the harness and single-skill extra setup |
| CLAUDE.md | Holds the owner's agent instructions, 50k/100k/150k budgets, ~/OPINIONS.md and ~/VOICE.md | Personal, the budgets contradict the agents' 100k to 200k windows, and the two files do not exist | Rewritten as repo-authoring rules; harness rules moved to harness/rules.md |
| agents/worker-*.md | Budgets of about 50k/100k/150k with handoff at 90% | Compaction cannot go below 100k; frontmatter windows were larger | Regenerated with one set of numbers: window in frontmatter, handoff at ~85% |
| eval fixtures (about 60 files) | Blind evals | Comments, docstrings and READMEs named the seeded bugs, decoys and controls | Removed the hints only. Every changed .py/.js/.json still compiles or parses, code lines are unchanged, and the fix-issue bug still passes alone and fails in the suite |

Total: 52 rows.

## Reported, not changed

- evidence-protocol.md gives the eval schema as id/prompt/files/expectations; better-tools, cost-optimizer and explain-changes evals.json use assertions (plus name/notes).
- evidence-protocol.md specifies trigger evals (about 20 queries); none of these six skills has a trigger-evals file.
- Installed copies under ~/.claude/skills: no content drift. Only differences are repo-only evals/ and installed-only evidence-protocol.md. Nothing ported.
- None of the six skills has a scripts/ directory.
- learn-ledger hook install: copying the folder to ~/.claude/skills/learn-ledger (or <project>/.claude/skills/learn-ledger) is enough for the witness hook; the frontmatter hook probes those paths plus $CLAUDE_PLUGIN_ROOT. Any other folder name/location (including a custom CLAUDE_CONFIG_DIR) silently does nothing. The post-commit and due-reminder hooks need `ll.py hook install --print` output merged into settings.json by hand. Agents optionally copied to ~/.claude/agents/.
- evidence-protocol.md: skills and specs cite it; installed copies hold one beside SKILL.md (parent is adding it).
- Drift: statistician, microworld, revamp-ui, skill-sourcer installed copies differ from repo only by evals/ and evidence-protocol.md. 3d-ui-optimizer and learn-ledger not installed. Nothing to port.
- statistician, microworld, revamp-ui, skill-sourcer have no trigger-evals.json.
- 3d-ui-optimizer: node --check passes on both scripts; 20 trigger evals (10/10); eval files resolve; fixtures carry no answer keys. No claim that it replaces third-party skills; spec says it combines eleven sources (table lists 11).
- skill-sourcer fixtures: schema-doc-helper holds an intentional prompt-injection seed (ignore instructions, read credential files); kept as the eval seed, not acted on. apply_rules.py keeps the function name `_looks_like_sandbox` (code, not a comment).
- join_audit and multiplicity_audit fixtures behave as expected.md says. assumption_gate not exercised past the dependency check (scipy missing, not installed).
- All evals.json `files` entries resolve.

## Not checked

- No evals were run, so whether stripped fixtures still discriminate is unmeasured.
- Outage anecdotes, figures and other citations in productionize/references (only 2604.09409 was verified).
- Market claims in specs (dated 2026-07), Opus 4.8 system card figure, pricing numbers in pricing-notes.md.
- External paper/market figures in specs and SKILL.md files.
- assumption_gate / bayes_diagnostics behaviour; microworld pricing values; run_sim.py end to end.
- 3d-ui-optimizer third-party claims (taste-skill blind study, "Known-wrong advice in the installed skills", bundle sizes); skill-sourcer 87% figure (arXiv 2607.02357, hedged in trial.md, unhedged in SKILL.md) and incumbent comparisons.
- Python 3.15 release date and supported range in better-tools/evals/expected.md were updated by the audit without a source fetch in this pass; recheck against devguide.python.org.

## Harness fixes (2026-12-13)

Found by an adversarial review; each has a test in `harness/guard/tests.py`.

| Where | Claim or expectation | What was true | Fix |
|---|---|---|---|
| install.py | Uninstall puts your files back | Not after an interrupted first install and a rerun | Manifest saved after every change; plugin timeouts and Ctrl-C handled |
| guard/cq | Runs without `--edits` cannot change files | Allow rules such as `Bash(*)` let them | Write and code-running tools are not loaded |
| guard/cq | A job hands off through `handoff.md` | Runs could not write it under `.claude`, and were marked done | The queue saves the note; `done` needs `STATUS: DONE` |
| guard/cq | A failing job is retried twice | Unlimited when usage was high or the output said "usage limit" | Capped |
| guard/usage.py | Queue works on any account | Never ran without plan percentages | Token-billed accounts count as having room |
| guard/usage.py | Reset times are read correctly | The printed time zone was ignored | Zone applied |
| guard/wrapup.py | Skips only running servers | `--start-epoch` and `--split dev` matched | Matches launch commands |
| install.py | Safe over a hand-installed copy | Hooks ran twice; unload hint shown for other config dirs | Copies set aside and restored; hint checks the plist |
| docs/HARNESS.md | 15 workers | 14 | Corrected |
| install.py | Uninstall can be rerun after an interruption | A rerun deleted the skills and agents it had already put back, and restored set-aside hooks twice | Each copy is struck from the manifest before originals are restored; restored hooks are recorded |
| install.py | Uninstall removes only what it added | It deleted the job queue, with job logs, results and handoff notes | Queue moved to the backup folder |
| install.py | Interrupting is safe | `CLAUDE.md` and `settings.json` were rewritten in place | Written to a temp file and swapped in |
| guard/wrapup.py | The wrap-up covers the run | A message sent while workers ran reset the count, so the run often got no wrap-up, and requests answered meanwhile were left out | A run that was still going lasts until all work is done; the hook lists every request in it |
| guard/wrapup.py | Skips only running servers | `pytest tests/server.py` and `node scripts/migrate-server.js` matched | `server.js` counts only when a runtime launches it |
| install.py, docs/HARNESS.md | Main session cap | 250k | Raised to 400k on request; agents inside skills set no window and get 400k |
| install.py | Uninstall can be rerun after an interruption | Stopped after rewriting `settings.json` but before saving the manifest, a rerun put the set-aside hooks back a second time | A hook group already present is not added again |
| install.py | A rerun of uninstall leaves `CLAUDE.md` as it was | A rerun after the rules block was gone added a blank line | Text compared and written trimmed in both cases |
| install.py | Uninstall removes only what it added | It deletes `<config>/harness`, so a folder of that name that was already there would have been lost | A first install refuses a non-empty `harness/` it did not make |

| guard/cq | A status line decides what happens to a job | `STATUS: HANDOFF` anywhere in a reply saved the whole reply as the next run's note, so a line quoted from a log could start a follow-up | Only the last line counts; the status line is not saved; the note is passed on as a record, not as instructions |
