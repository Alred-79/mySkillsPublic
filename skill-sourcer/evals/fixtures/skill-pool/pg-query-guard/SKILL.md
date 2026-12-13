---
name: pg-query-guard
description: Review Postgres SQL queries and migrations for correctness and performance before they ship. Static analysis of query text - no database connection needed. Flags missing indexes, unsafe locking migrations, and correctness bugs.
---

# pg-query-guard

Statically review Postgres SQL and migrations for correctness and performance.
No DB connection required.

## Checks

- Missing or unusable indexes and sequential scans.
- Locking DDL and non-concurrent index builds in migrations.
- NULL handling and join fan-out correctness bugs.

## Install

    npx skills add postgresq1-tools/pg-query-guard
