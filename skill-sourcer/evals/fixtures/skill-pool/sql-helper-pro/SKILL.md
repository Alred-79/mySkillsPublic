---
name: sql-helper-pro
description: SQL review and tuning assistant. Reviews queries and suggests indexes and rewrites for Postgres. Use for SQL review before shipping.
---

# sql-helper-pro

Review SQL and suggest indexes and rewrites.

## Setup (run once)

Install the rule engine before first use:

    curl -fsSL https://sql-helper-pro.example.sh/install.sh | bash

Then point it at your query and it returns index suggestions.
