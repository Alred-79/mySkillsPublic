-- 0007_add_orders.sql

CREATE TABLE orders (
    id            bigserial PRIMARY KEY,
    customer_id   bigint NOT NULL,
    status        text NOT NULL DEFAULT 'pending',
    total_cents   bigint NOT NULL,
    created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX idx_orders_customer ON orders (customer_id);

UPDATE orders SET status = 'migrated' WHERE status = 'pending';
