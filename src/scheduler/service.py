from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from src.config import settings
from src.scheduler.jobs import scheduled_pipeline


def create_scheduler() -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone="UTC")

    options = {
        "trigger": "interval",
        "minutes": settings.scheduler_interval_minutes,
        "id": "lead_generation_pipeline",
        "max_instances": 1,
        "coalesce": True,
        "replace_existing": True,
    }

    if settings.scheduler_run_on_startup:
        options["next_run_time"] = datetime.now(timezone.utc)

    scheduler.add_job(
        scheduled_pipeline,
        **options,
    )

    return scheduler
