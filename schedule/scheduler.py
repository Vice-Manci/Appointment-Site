import logging
import os
import threading

from apscheduler.executors.pool import ThreadPoolExecutor
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from .payment_maintenance import run_payment_maintenance

logger = logging.getLogger(__name__)

_lock = threading.Lock()
_scheduler: BackgroundScheduler | None = None


def _maintenance_job() -> None:
    try:
        stats = run_payment_maintenance()
        logger.info("Payment maintenance finished: %s", stats)
    except Exception:
        logger.exception("Payment maintenance job failed")


def start_scheduler() -> None:
    global _scheduler

    with _lock:
        if _scheduler is not None and _scheduler.running:
            return

        interval_minutes = int(os.getenv("PAYMENT_MAINTENANCE_INTERVAL_MINUTES", "5"))

        scheduler = BackgroundScheduler(
            executors={"default": ThreadPoolExecutor(max_workers=1)},
            job_defaults={
                "coalesce": True,
                "max_instances": 1,
                "misfire_grace_time": 60,
            },
        )
        scheduler.add_job(
            _maintenance_job,
            trigger=IntervalTrigger(minutes=interval_minutes),
            id="payment_maintenance",
            replace_existing=True,
        )
        scheduler.start()
        _scheduler = scheduler
        logger.info(
            "APScheduler started (payment_maintenance every %s min)",
            interval_minutes,
        )
