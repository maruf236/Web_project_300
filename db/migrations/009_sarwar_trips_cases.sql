-- Weeks 6-7 (Sarwar): trips/GPS, complaints, no-shows, suspension. Safe to re-run. Run AFTER schema.sql and 004-008.
ALTER TABLE gps_points ADD COLUMN IF NOT EXISTS user_id uuid REFERENCES users(id);     -- which phone sent the point
CREATE INDEX IF NOT EXISTS gps_points_trip_ix ON gps_points (trip_id, recorded_at);
CREATE INDEX IF NOT EXISTS trips_state_ix ON trips (state, started_at);

ALTER TABLE complaints
  ADD COLUMN IF NOT EXISTS outcome    text,
  ADD COLUMN IF NOT EXISTS decided_by uuid REFERENCES users(id),
  ADD COLUMN IF NOT EXISTS decided_at timestamptz;
CREATE INDEX IF NOT EXISTS complaints_status_ix ON complaints (status, created_at);

ALTER TABLE no_shows
  ADD COLUMN IF NOT EXISTS reporter_id uuid REFERENCES users(id),
  ADD COLUMN IF NOT EXISTS details text,
  ADD COLUMN IF NOT EXISTS evidence_key text,
  ADD COLUMN IF NOT EXISTS evidence_mime text,
  ADD COLUMN IF NOT EXISTS response text,
  ADD COLUMN IF NOT EXISTS responded_at timestamptz,
  ADD COLUMN IF NOT EXISTS decision_note text,
  ADD COLUMN IF NOT EXISTS decided_by uuid REFERENCES users(id),
  ADD COLUMN IF NOT EXISTS decided_at timestamptz,
  ADD COLUMN IF NOT EXISTS appeal_text text,
  ADD COLUMN IF NOT EXISTS appealed_at timestamptz,
  ADD COLUMN IF NOT EXISTS suspension_applied_at timestamptz;     -- marks the confirmed no-shows that caused one suspension
CREATE UNIQUE INDEX IF NOT EXISTS no_shows_one_per_booking ON no_shows (booking_id);
CREATE INDEX IF NOT EXISTS no_shows_accused_ix ON no_shows (accused_id, status);

ALTER TABLE users ADD COLUMN IF NOT EXISTS suspension_reason text;       -- 'no_show' or 'admin'; NULL when not suspended
ALTER TABLE payment_attempts ADD COLUMN IF NOT EXISTS refund_ref text;   -- reference of a refund paid manually
