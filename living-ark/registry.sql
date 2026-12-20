CREATE SCHEMA IF NOT EXISTS living_ark;
CREATE TABLE IF NOT EXISTS living_ark.run_receipts (
 receipt_id text PRIMARY KEY CHECK (receipt_id ~ '^[0-9a-f]{64}$'),
 mirror_id uuid NOT NULL,
 node_id uuid NOT NULL,
 received_at timestamptz NOT NULL DEFAULT now(),
 body jsonb NOT NULL CHECK (body->>'schema' = 'living-ark.run.v1')
);
CREATE INDEX IF NOT EXISTS run_receipts_mirror_time ON living_ark.run_receipts(mirror_id, received_at);
