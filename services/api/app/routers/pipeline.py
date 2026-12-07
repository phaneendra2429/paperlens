import asyncio
import json
import uuid
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from paperlens_schemas.common import JobStatus, ReadingLevel
from services.api.app.jobs.pipeline import run_paper_pipeline
from services.api.app.reaper import utc_now_iso
from services.api.app.session import get_session_id, rate_limiter
from services.api.app.state import AppContainer, get_container

router = APIRouter(prefix="/api/v1", tags=["pipeline"])


class GenerateRequest(BaseModel):
    reading_level: ReadingLevel = ReadingLevel.COMPLETE_BEGINNER


@router.get("/papers/{paper_id}/job")
async def get_job_status(
    paper_id: str,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    paper = await container.db.fetch_one(
        "SELECT id FROM papers WHERE id = ? AND session_id = ?", (paper_id, session_id)
    )
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found in this session.")
    job = await container.db.fetch_one(
        "SELECT * FROM generation_jobs WHERE paper_id = ? ORDER BY started_at DESC LIMIT 1",
        (paper_id,),
    )
    if not job:
        raise HTTPException(status_code=404, detail="No processing job found.")
    return job


@router.get("/papers/{paper_id}/job/events")
async def stream_job_events(
    paper_id: str,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    paper = await container.db.fetch_one(
        "SELECT id FROM papers WHERE id = ? AND session_id = ?", (paper_id, session_id)
    )
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found in this session.")

    async def event_stream():
        for _ in range(120):
            job = await container.db.fetch_one(
                "SELECT * FROM generation_jobs WHERE paper_id = ? ORDER BY started_at DESC LIMIT 1",
                (paper_id,),
            )
            if job:
                yield f"data: {json.dumps(job)}\n\n"
                if job["status"] in {"ready", "needs_review", "failed"}:
                    break
            await asyncio.sleep(0.5)

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.post("/papers/{paper_id}/generate")
async def regenerate_lesson(
    paper_id: str,
    request: Request,
    payload: GenerateRequest,
    background_tasks: BackgroundTasks,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    if container.settings.rate_limit_enabled:
        client_ip = request.client.host if request.client else "unknown"
        rate_limiter.check(
            f"upload:{client_ip}:{session_id}",
            container.settings.rate_limit_uploads_per_hour,
        )

    paper = await container.db.fetch_one(
        "SELECT id FROM papers WHERE id = ? AND session_id = ?", (paper_id, session_id)
    )
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found in this session.")

    job_id = f"job_{uuid.uuid4().hex[:12]}"
    now = utc_now_iso()
    await container.db.execute(
        "UPDATE papers SET reading_level = ?, ingest_status = ? WHERE id = ?",
        (payload.reading_level.value, JobStatus.QUEUED.value, paper_id),
    )
    await container.db.execute(
        """
        INSERT INTO generation_jobs (id, paper_id, status, current_stage, progress_pct, started_at)
        VALUES (?, ?, ?, ?, 5, ?)
        """,
        (job_id, paper_id, JobStatus.QUEUED.value, JobStatus.QUEUED.value, now),
    )
    background_tasks.add_task(
        run_paper_pipeline, container, paper_id, job_id, payload.reading_level
    )
    return {"paper_id": paper_id, "job_id": job_id}
