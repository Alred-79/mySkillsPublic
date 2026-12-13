-- Initial schema.
-- Postgres is provisioned with max_connections = 100.

CREATE TABLE orders (
  id          serial PRIMARY KEY,
  customer_id integer NOT NULL,
  amount_cents integer NOT NULL,
  status      text NOT NULL DEFAULT 'created',
  created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE customers (
  id   integer PRIMARY KEY,
  name text NOT NULL
);
