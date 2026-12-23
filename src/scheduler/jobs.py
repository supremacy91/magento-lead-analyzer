import logging

from src.pipeline.service import (
    PipelineAlreadyRunning,
    run_pipeline,
)


logger = logging.getLogger("uvicorn.error")


async def scheduled_pipeline():
    logger.info("Scheduled pipeline started")

    try:
        result = await run_pipeline()

        logger.info(
            "Scheduled pipeline finished: %s",
            result,
        )

    except PipelineAlreadyRunning:
        logger.warning(
            "Pipeline is already running"
        )

    except Exception as exc:
        logger.error(
            "Scheduled pipeline failed: %s",
            type(exc).__name__,
        )