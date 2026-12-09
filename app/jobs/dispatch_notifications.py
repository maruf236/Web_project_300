"""Send queued email/SMS notifications.
Run once (cron / Windows Task Scheduler):  python -m app.jobs.dispatch_notifications
Run as a loop while developing:            python -m app.jobs.dispatch_notifications --every 30"""
import argparse, logging, time
from ..db import tx
from ..services.notifier import dispatch_pending

def run_once():
    with tx() as cur:
        return dispatch_pending(cur)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    p = argparse.ArgumentParser(); p.add_argument("--every", type=int, default=0, help="repeat every N seconds")
    a = p.parse_args()
    while True:
        print(run_once(), flush=True)
        if not a.every:
            break
        time.sleep(a.every)
