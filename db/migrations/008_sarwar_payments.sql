-- Week 5 (Sarwar): bKash payments. Safe to re-run. Run AFTER schema.sql and 004-007.
ALTER TABLE payment_attempts
  ADD COLUMN IF NOT EXISTS gateway_trx_id text,                                -- bKash transaction id, shown on the receipt
  ADD COLUMN IF NOT EXISTS needs_refund   boolean NOT NULL DEFAULT false;      -- money received but booking not confirmed (OR-03)
-- a booking can be paid only once, even if two payments finish at the same moment (AT-11)
CREATE UNIQUE INDEX IF NOT EXISTS payment_one_confirmed_per_booking ON payment_attempts (booking_id) WHERE state = 'confirmed';
CREATE INDEX IF NOT EXISTS payment_attempts_booking_ix ON payment_attempts (booking_id);
CREATE INDEX IF NOT EXISTS payment_attempts_pending_ix ON payment_attempts (created_at) WHERE state = 'initiated';
