-- Week 4 (Sarwar): notification engine columns. Safe to re-run. Run AFTER schema.sql and 004-006.
ALTER TABLE notifications
  ADD COLUMN IF NOT EXISTS read_at    timestamptz,                 -- in-app "read" mark
  ADD COLUMN IF NOT EXISTS attempts   int NOT NULL DEFAULT 0,      -- send attempts for email/sms
  ADD COLUMN IF NOT EXISTS last_error text;
CREATE INDEX IF NOT EXISTS notifications_inapp_ix ON notifications (user_id, id DESC) WHERE channel = 'in_app';
CREATE INDEX IF NOT EXISTS notifications_queue_ix ON notifications (id) WHERE sent_at IS NULL AND channel IN ('email','sms');
