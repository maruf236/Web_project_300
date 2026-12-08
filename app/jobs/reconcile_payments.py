"""Re-check unfinished bKash payments. Run every few minutes:  python -m app.jobs.reconcile_payments"""
import logging
from ..services import payment_flow

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(payment_flow.reconcile_stale())
