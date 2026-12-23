import asyncio
import logging

from contextlib import suppress
from copy import deepcopy
from datetime import datetime, timezone

from src.config import settings
from src.database.session import AsyncSessionLocal
from src.repositories.website import get_website_statistics
from src.services.analysis.service import run_analysis
from src.services.contacts.service import run_contact_search
from src.services.detection.service import run_detection
from src.services.discovery.service import discover_websites
from src.services.scoring.service import run_scoring


logger = logging.getLogger("uvicorn.error")


ACTIVE_STATUSES = (
    "pending",
    "detected",
    "analyzed",
    "contact_checked",
)


class PipelineAlreadyRunning(Exception):
    pass


_pipeline_task: asyncio.Task | None = None

_pipeline_state = {
    "status": "idle",
    "current_stage": None,
    "results": {},
}


def get_pipeline_status() -> dict:
    return deepcopy(_pipeline_state)


async def get_database_stats() -> dict:
    async with AsyncSessionLocal() as session:
        return await get_website_statistics(session)


def get_limits(limit: int | None = None) -> dict:
    if limit is not None:
        if not 1 <= limit <= 500:
            raise ValueError("Limit must be between 1 and 500")

        return {
            "discovery": limit,
            "detection": limit,
            "analysis": limit,
            "contacts": limit,
            "scoring": limit,
        }

    return {
        "discovery": settings.pipeline_discovery_limit,
        "detection": settings.pipeline_detection_limit,
        "analysis": settings.pipeline_analysis_limit,
        "contacts": settings.pipeline_contacts_limit,
        "scoring": settings.pipeline_scoring_limit,
    }


async def run_stage(
    name,
    handler,
    total_limit: int,
    batch_size: int,
) -> dict:
    result = {
        "status": "running",
        "processed": 0,
        "batches": 0,
        "limit": total_limit,
    }

    _pipeline_state["current_stage"] = name
    _pipeline_state["results"][name] = result

    try:
        while result["processed"] < total_limit:
            remaining = (
                total_limit - result["processed"]
            )

            current_limit = min(
                batch_size,
                remaining,
            )

            async with AsyncSessionLocal() as session:
                batch_result = await handler(
                    session=session,
                    limit=current_limit,
                )

            processed = batch_result["processed"]

            if (
                type(processed) is not int
                or not 0 <= processed <= current_limit
            ):
                raise ValueError(
                    "Invalid processed count"
                )

            if processed == 0:
                result["stop_reason"] = "queue_empty"
                break

            result["batches"] += 1

            for key, value in batch_result.items():
                if type(value) is int:
                    result[key] = (
                        result.get(key, 0) + value
                    )

            logger.info(
                "Pipeline %s: %s/%s processed",
                name,
                result["processed"],
                total_limit,
            )

            # Если весь пакет технического анализа
            # завершился частично, не расходуем
            # дополнительные запросы в этом запуске.
            if (
                name == "analysis"
                and batch_result.get("partial", 0)
                == processed
            ):
                result["stop_reason"] = (
                    "all_analyses_partial"
                )
                break

            if processed < current_limit:
                result["stop_reason"] = "queue_empty"
                break

        result.setdefault(
            "stop_reason",
            "limit_reached",
        )

        if (
            result.get("errors", 0)
            or result.get("partial", 0)
        ):
            result["status"] = "completed_with_errors"
        else:
            result["status"] = "success"

    except Exception as exc:
        result["status"] = "error"
        result["error"] = type(exc).__name__

        logger.error(
            "Pipeline stage %s failed: %s",
            name,
            type(exc).__name__,
        )

    return result


async def run_discovery(
    limit: int,
    statistics: dict,
) -> dict:
    _pipeline_state["current_stage"] = "discovery"

    backlog = sum(
        statistics.get(status, 0)
        for status in ACTIVE_STATUSES
    )

    if backlog > 0:
        return {
            "status": "skipped",
            "reason": "existing_backlog",
            "backlog": backlog,
            "inserted": 0,
        }

    try:
        async with AsyncSessionLocal() as session:
            result = await discover_websites(
                session=session,
                limit=limit,
            )

        return {
            "status": "success",
            **result,
        }

    except Exception as exc:
        logger.error(
            "Discovery failed: %s",
            type(exc).__name__,
        )

        return {
            "status": "error",
            "error": type(exc).__name__,
        }


async def execute_pipeline(limits: dict) -> dict:
    started_at = datetime.now(timezone.utc)

    try:
        statistics = await get_database_stats()

        _pipeline_state["before"] = statistics

        discovery = await run_discovery(
            limit=limits["discovery"],
            statistics=statistics,
        )

        _pipeline_state["results"]["discovery"] = (
            discovery
        )

        stages = (
            ("detection", run_detection, 100),
            ("analysis", run_analysis, 10),
            ("contacts", run_contact_search, 50),
            ("scoring", run_scoring, 500),
        )

        for name, handler, batch_size in stages:
            await run_stage(
                name=name,
                handler=handler,
                total_limit=limits[name],
                batch_size=batch_size,
            )

        final_statistics = await get_database_stats()

        _pipeline_state["after"] = final_statistics

        _pipeline_state["new_leads"] = (
            final_statistics.get("scored", 0)
            - statistics.get("scored", 0)
        )

        _pipeline_state["remaining_backlog"] = sum(
            final_statistics.get(status, 0)
            for status in ACTIVE_STATUSES
        )

        has_errors = any(
            result["status"] in (
                "error",
                "completed_with_errors",
            )
            for result
            in _pipeline_state["results"].values()
        )

        _pipeline_state["status"] = (
            "completed_with_errors"
            if has_errors
            else "completed"
        )

    except asyncio.CancelledError:
        _pipeline_state["status"] = "cancelled"
        raise

    except Exception as exc:
        _pipeline_state["status"] = "failed"
        _pipeline_state["error"] = type(exc).__name__

        logger.error(
            "Pipeline failed: %s",
            type(exc).__name__,
        )

    finally:
        finished_at = datetime.now(timezone.utc)

        _pipeline_state["current_stage"] = None

        _pipeline_state["finished_at"] = (
            finished_at.isoformat()
        )

        _pipeline_state["duration_seconds"] = round(
            (finished_at - started_at).total_seconds(),
            2,
        )

    return get_pipeline_status()


def launch_pipeline(
    limit: int | None = None,
) -> asyncio.Task:
    global _pipeline_task
    global _pipeline_state

    if (
        _pipeline_task is not None
        and not _pipeline_task.done()
    ):
        raise PipelineAlreadyRunning()

    limits = get_limits(limit)

    _pipeline_state = {
        "status": "running",
        "started_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "current_stage": None,
        "limits": limits,
        "results": {},
    }

    _pipeline_task = asyncio.create_task(
        execute_pipeline(limits)
    )

    return _pipeline_task


async def run_pipeline(
    limit: int | None = None,
) -> dict:
    task = launch_pipeline(limit)

    return await asyncio.shield(task)


async def stop_pipeline() -> None:
    if (
        _pipeline_task is not None
        and not _pipeline_task.done()
    ):
        _pipeline_task.cancel()

        with suppress(asyncio.CancelledError):
            await _pipeline_task

        if _pipeline_state["status"] == "running":
            _pipeline_state["status"] = "cancelled"
            _pipeline_state["current_stage"] = None
