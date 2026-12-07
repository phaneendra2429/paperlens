import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from services.api.app.reaper import reap_expired_papers
from services.api.app.routers import lessons, notes, papers, pipeline, progress, quiz, tutor
from services.api.app.state import get_container


async def _reaper_loop() -> None:
    container = get_container()
    while True:
        try:
            await reap_expired_papers(container.db, container.storage)
        except Exception:
            pass
        await asyncio.sleep(container.settings.reaper_interval_seconds)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    task = asyncio.create_task(_reaper_loop())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


def create_app() -> FastAPI:
    container = get_container()
    app = FastAPI(
        title=container.settings.app_name,
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=container.settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(papers.router)
    app.include_router(pipeline.router)
    app.include_router(lessons.router)
    app.include_router(quiz.router)
    app.include_router(tutor.router)
    app.include_router(progress.router)
    app.include_router(notes.router)

    @app.get("/health")
    async def health():
        return {
            "status": "ok",
            "provider": container.get_provider().name,
            "ttl_minutes": container.settings.paper_ttl_minutes,
        }

    return app


app = create_app()
