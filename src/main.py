from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.analysis import router as analysis_router
from src.api.contacts import router as contacts_router
from src.api.detection import router as detection_router
from src.api.discovery import router as discovery_router
from src.api.leads import router as leads_router
from src.api.pipeline import router as pipeline_router
from src.api.scoring import router as scoring_router
from src.config import settings
from src.database.session import engine, get_session
from src.pipeline.service import stop_pipeline
from src.scheduler.service import create_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler = None

    if settings.scheduler_enabled:
        scheduler = create_scheduler()
        scheduler.start()

    try:
        yield

    finally:
        if scheduler is not None:
            scheduler.shutdown(wait=False)

        await stop_pipeline()
        await engine.dispose()


app = FastAPI(
    title="Magento Lead Analyzer",
    description="Automated B2B lead generation for Magento stores",
    version="0.1.0",
    lifespan=lifespan,
)


app.include_router(discovery_router)
app.include_router(detection_router)
app.include_router(analysis_router)
app.include_router(contacts_router)
app.include_router(scoring_router)
app.include_router(pipeline_router)
app.include_router(leads_router)


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok"}


@app.get("/health/db", tags=["Health"])
async def database_health_check(
    session: AsyncSession = Depends(get_session),
):
    await session.execute(text("SELECT 1"))

    return {"database": "connected"}