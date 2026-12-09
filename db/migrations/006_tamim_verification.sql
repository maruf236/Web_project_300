-- Weeks 4-5 (Tamim): verification documents. Safe to re-run. Run AFTER schema.sql and 004-005.
ALTER TABLE verification_documents
  ADD COLUMN IF NOT EXISTS assigned_to   uuid REFERENCES users(id),   -- officer who claimed it (review only assigned evidence)
  ADD COLUMN IF NOT EXISTS assigned_at   timestamptz,
  ADD COLUMN IF NOT EXISTS mime          text,
  ADD COLUMN IF NOT EXISTS size_bytes    int,
  ADD COLUMN IF NOT EXISTS original_name text;
CREATE INDEX IF NOT EXISTS vdocs_queue_ix ON verification_documents (status, assigned_to, uploaded_at);
CREATE INDEX IF NOT EXISTS vdocs_user_ix  ON verification_documents (user_id, doc_type, uploaded_at DESC);
