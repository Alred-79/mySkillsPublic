-- Migration 002: link orders to customers and require a region.
-- Runs against the live production database during deploy.


ALTER TABLE orders
  ADD CONSTRAINT orders_customer_fk FOREIGN KEY (customer_id) REFERENCES customers (id);

ALTER TABLE orders
  ADD COLUMN region text NOT NULL DEFAULT 'us-east';

-- The settlement job does read-modify-write on order balances and relies on REPEATABLE
-- READ to prevent lost updates.
