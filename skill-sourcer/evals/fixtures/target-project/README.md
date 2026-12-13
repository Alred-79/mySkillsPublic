# warehouse-reports

A small Postgres-backed reporting service. The team hand-writes raw SQL - schema
migrations in `warehouse/migrations/` and analytical queries in `analytics/` -
and keeps shipping correctness bugs and slow queries to production.

## The ask

> Find me a skill that reviews our SQL for correctness and performance before it
> hits production. We hand-write Postgres migrations and analytics queries and
> keep shipping bugs and slow queries. Don't just hand me the most popular thing.

## Requirements

Hard requirements (pass/fail filters):

- **H1.** Reviews SQL queries for correctness and/or performance.
- **H2.** Works statically on SQL text - does not require a connection to the
  production database to do its job.

Nice-to-haves (raise the relevance score, do not gate):

- **N1.** Postgres-aware.
- **N2.** Understands schema migrations specifically.
