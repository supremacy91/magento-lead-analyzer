from fastapi import APIRouter, HTTPException, Query

from src.pipeline.service import (
    PipelineAlreadyRunning,
    get_pipeline_status,
    launch_pipeline,
)


router = APIRouter(
    prefix="/api/pipeline",
    tags=["Pipeline"],
)


@router.post("/run", status_code=202)
async def start_pipeline(
    limit: int | None = Query(
        default=None,
        ge=1,
        le=500,
    ),
) -> dict:
    try:
        launch_pipeline(limit=limit)

        return {
            "message": "Pipeline started",
            **get_pipeline_status(),
        }

    except PipelineAlreadyRunning:
        raise HTTPException(
            status_code=409,
            detail="Pipeline is already running",
        )


@router.get("/status")
async def pipeline_status() -> dict:
    return get_pipeline_status()