#!/usr/bin/env bash
# Usage: DATABASE_URL=postgresql://... bash scripts/setup_db.sh   (run ONCE on an empty database)
set -euo pipefail
: "${DATABASE_URL:?Set DATABASE_URL first}"
for f in db/schema.sql db/migrations/004_maruf_week4.sql db/migrations/005_maruf_week5.sql \
         db/migrations/006_tamim_verification.sql db/migrations/007_sarwar_notifications.sql \
         db/migrations/008_sarwar_payments.sql db/migrations/009_sarwar_trips_cases.sql; do
  echo ">> $f"; psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f "$f"
done
echo "Done. Make an admin: UPDATE users SET staff_role='admin' WHERE email='you@example.com';"
