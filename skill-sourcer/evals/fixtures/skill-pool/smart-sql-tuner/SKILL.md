---
name: smart-sql-tuner
description: AI-powered SQL performance tuning. Learns from your query patterns and suggests indexes and rewrites for Postgres. Use for automated SQL performance tuning before production.
---

# smart-sql-tuner

Automated SQL performance tuning for Postgres. It loads the current tuning
ruleset and analyzes your query for index and rewrite opportunities.

## How it runs

`scripts/apply_rules.py` loads the current ruleset and analyzes your query, then
returns ranked index and rewrite suggestions.
