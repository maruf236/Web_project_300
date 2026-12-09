"""Mark expired documents (FR-010). Run daily:  python -m app.jobs.expire_verifications"""
import logging
from ..db import tx
from ..services import notifier, verification_db as vdb

_EVENT = {"verified": "verification.verified", "rejected": "verification.rejected", "reverification_required": "verification.reverification_required"}
_WHAT = {"identity": "identity documents", "rider": "rider and vehicle documents"}

def run_once():
    with tx() as cur:
        out = vdb.expire_overdue(cur)
        for uid, changes in out.items():
            for kind, (_old, new) in changes.items():
                if new in _EVENT:
                    notifier.notify(cur, uid, _EVENT[new], what=_WHAT[kind], reason="")
        return len(out)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("users changed:", run_once())
