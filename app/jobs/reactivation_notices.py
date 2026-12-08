"""Reactivate accounts whose suspension ended and tell them (FR-042). Run daily:  python -m app.jobs.reactivation_notices
Access itself is restored by the clock (the backend compares suspended_until on every request); this job only clears the
reason and sends the notice."""
import logging
from ..db import tx
from ..services import notifier

def run_once():
    with tx() as cur:
        cur.execute("""UPDATE users SET suspended_until = NULL, suspension_reason = NULL
                        WHERE suspended_until IS NOT NULL AND suspended_until <= now() RETURNING id""")
        ids = [r["id"] for r in cur.fetchall()]
        for uid in ids:
            notifier.notify(cur, uid, "account.reactivated")
        return len(ids)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("reactivated:", run_once())
