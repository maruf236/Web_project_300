"""Move trips nobody ended to 'Review Required' (FR-040). Run every hour:  python -m app.jobs.review_stale_trips"""
import logging
from ..db import tx
from ..services import trip_service

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with tx() as cur:
        print("moved to review:", trip_service.mark_stale(cur))
