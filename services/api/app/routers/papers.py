import asyncio
import json
import uuid
from typing import List, Optional
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel

from ai.extract import PDFValidationError, validate_pdf_bytes
from infra.db.sample_paper import get_sample_paper_pdf_bytes
from paperlens_schemas.common import JobStatus, ReadingLevel
from services.api.app.jobs.pipeline import run_paper_pipeline
from services.api.app.reaper import (
    delete_paper_and_file,
    ensure_storage_capacity,
    expires_at_iso,
    utc_now_iso,
)
from services.api.app.session import get_session_id, rate_limiter
from services.api.app.state import AppContainer, get_container

router = APIRouter(prefix="/api/v1", tags=["papers"])


class PaperUpdateRequest(BaseModel):
    title: Optional[str] = None
    authors: Optional[List[str]] = None
    categories: Optional[List[str]] = None
    reading_level: Optional[ReadingLevel] = None


def _format_paper_summary(row: dict, progress_row: Optional[dict], attempts: list[dict]) -> dict:
    completed = json.loads(progress_row["completed_stages_json"]) if progress_row else []
    current_stage = progress_row["current_stage"] if progress_row else 1
    mastery = None
    if attempts:
        mastery = round(sum(float(a["score"]) for a in attempts) / len(attempts), 2)
    return {
        "id": row["id"],
        "filename": row["filename"],
        "title": row["title"],
        "authors": json.loads(row["authors_json"]),
        "year": row["year"],
        "abstract": row["abstract"],
        "page_count": row["page_count"],
        "ingest_status": row["ingest_status"],
        "parse_quality": row["parse_quality"],
        "quality_report": json.loads(row["quality_report_json"]),
        "categories": json.loads(row["categories_json"]),
        "difficulty_estimate": row["difficulty_estimate"],
        "reading_level": row["reading_level"],
        "completed_stages": completed,
        "current_stage": current_stage,
        "quiz_mastery": mastery,
        "expires_at": row["expires_at"],
        "created_at": row["created_at"],
        "last_opened_at": row["last_opened_at"],
    }


async def _create_and_dispatch_paper(
    container: AppContainer,
    *,
    session_id: str,
    pdf_bytes: bytes,
    filename: str,
    sha256: str,
    reading_level: ReadingLevel,
    background_tasks: BackgroundTasks,
    sync_run: bool = False,
) -> dict:
    await ensure_storage_capacity(
        container.db,
        container.storage,
        len(pdf_bytes),
        container.settings.max_total_storage_mb,
    )

    # Deduplicate within same session
    existing = await container.db.fetch_one(
        "SELECT id FROM papers WHERE session_id = ? AND sha256 = ?",
        (session_id, sha256),
    )
    if existing:
        job = await container.db.fetch_one(
            "SELECT id FROM generation_jobs WHERE paper_id = ? ORDER BY started_at DESC LIMIT 1",
            (existing["id"],),
        )
        return {
            "paper_id": existing["id"],
            "job_id": job["id"] if job else "",
            "deduplicated": True,
        }

    paper_id = f"paper_{uuid.uuid4().hex[:12]}"
    job_id = f"job_{uuid.uuid4().hex[:12]}"
    object_key = f"{session_id}/{paper_id}.pdf"
    now = utc_now_iso()
    exp = expires_at_iso(container.settings.paper_ttl_minutes)

    container.storage.save_bytes(object_key, pdf_bytes)

    await container.db.execute(
        """
        INSERT INTO papers (
            id, session_id, filename, sha256, file_size_bytes, object_key,
            title, ingest_status, reading_level, expires_at, created_at, last_opened_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            paper_id,
            session_id,
            filename,
            sha256,
            len(pdf_bytes),
            object_key,
            filename.rsplit(".", 1)[0],
            JobStatus.QUEUED.value,
            reading_level.value,
            exp,
            now,
            now,
        ),
    )
    await container.db.execute(
        """
        INSERT INTO learning_progress (paper_id, session_id, current_stage, completed_stages_json, reading_level, last_opened_at)
        VALUES (?, ?, 1, '[]', ?, ?)
        """,
        (paper_id, session_id, reading_level.value, now),
    )
    await container.db.execute(
        """
        INSERT INTO generation_jobs (id, paper_id, status, current_stage, progress_pct, started_at)
        VALUES (?, ?, ?, ?, 5, ?)
        """,
        (job_id, paper_id, JobStatus.QUEUED.value, JobStatus.QUEUED.value, now),
    )

    if sync_run:
        await run_paper_pipeline(container, paper_id, job_id, reading_level)
    else:
        background_tasks.add_task(run_paper_pipeline, container, paper_id, job_id, reading_level)

    return {"paper_id": paper_id, "job_id": job_id, "deduplicated": False}


@router.post("/papers")
async def upload_paper(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    reading_level: ReadingLevel = Form(default=ReadingLevel.COMPLETE_BEGINNER),
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    if container.settings.rate_limit_enabled:
        client_ip = request.client.host if request.client else "unknown"
        rate_limiter.check(
            f"upload:{client_ip}:{session_id}",
            container.settings.rate_limit_uploads_per_hour,
        )

    raw = await file.read()
    try:
        validated = validate_pdf_bytes(
            raw,
            filename=file.filename or "paper.pdf",
            content_type=file.content_type,
            max_size_mb=container.settings.max_pdf_size_mb,
        )
    except PDFValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    try:
        return await _create_and_dispatch_paper(
            container,
            session_id=session_id,
            pdf_bytes=raw,
            filename=validated.filename,
            sha256=validated.sha256,
            reading_level=reading_level,
            background_tasks=background_tasks,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=507, detail=str(exc))


@router.post("/papers/sample")
async def load_sample_paper(
    background_tasks: BackgroundTasks,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    pdf_bytes = get_sample_paper_pdf_bytes()
    validated = validate_pdf_bytes(
        pdf_bytes,
        filename="positional_recall_sample_study.pdf",
        content_type="application/pdf",
        max_size_mb=container.settings.max_pdf_size_mb,
    )
    return await _create_and_dispatch_paper(
        container,
        session_id=session_id,
        pdf_bytes=pdf_bytes,
        filename=validated.filename,
        sha256=validated.sha256,
        reading_level=ReadingLevel.COMPLETE_BEGINNER,
        background_tasks=background_tasks,
        sync_run=True,
    )


@router.get("/papers")
async def list_papers(
    q: Optional[str] = None,
    status: Optional[str] = None,
    category: Optional[str] = None,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    rows = await container.db.fetch_all(
        "SELECT * FROM papers WHERE session_id = ? ORDER BY last_opened_at DESC",
        (session_id,),
    )
    items = []
    for r in rows:
        if status and r["ingest_status"] != status:
            continue
        if q and q.lower() not in (r["title"] + " " + r["filename"]).lower():
            continue
        cats = json.loads(r["categories_json"])
        if category and not any(c.get("category") == category for c in cats):
            continue
        prog = await container.db.fetch_one(
            "SELECT * FROM learning_progress WHERE paper_id = ?", (r["id"],)
        )
        attempts = await container.db.fetch_all(
            "SELECT score FROM quiz_attempts WHERE paper_id = ?", (r["id"],)
        )
        items.append(_format_paper_summary(r, prog, attempts))
    return {"papers": items}


@router.get("/papers/{paper_id}")
async def get_paper(
    paper_id: str,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    row = await container.db.fetch_one(
        "SELECT * FROM papers WHERE id = ? AND session_id = ?", (paper_id, session_id)
    )
    if not row:
        raise HTTPException(status_code=404, detail="Paper not found in this session.")
    prog = await container.db.fetch_one(
        "SELECT * FROM learning_progress WHERE paper_id = ?", (paper_id,)
    )
    attempts = await container.db.fetch_all(
        "SELECT score FROM quiz_attempts WHERE paper_id = ?", (paper_id,)
    )
    return _format_paper_summary(row, prog, attempts)


@router.patch("/papers/{paper_id}")
async def update_paper_metadata(
    paper_id: str,
    payload: PaperUpdateRequest,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    row = await container.db.fetch_one(
        "SELECT * FROM papers WHERE id = ? AND session_id = ?", (paper_id, session_id)
    )
    if not row:
        raise HTTPException(status_code=404, detail="Paper not found in this session.")

    title = payload.title if payload.title is not None else row["title"]
    authors_json = (
        json.dumps(payload.authors) if payload.authors is not None else row["authors_json"]
    )
    cats_json = row["categories_json"]
    if payload.categories is not None:
        cats_json = json.dumps(
            [
                {"category": c, "confidence": 1.0, "rationale": "Manually confirmed by learner."}
                for c in payload.categories
            ]
        )
    level = payload.reading_level.value if payload.reading_level else row["reading_level"]

    await container.db.execute(
        """
        UPDATE papers SET title = ?, authors_json = ?, categories_json = ?, reading_level = ?
        WHERE id = ?
        """,
        (title, authors_json, cats_json, level, paper_id),
    )
    return await get_paper(paper_id, session_id=session_id, container=container)


@router.delete("/papers/{paper_id}")
async def delete_paper(
    paper_id: str,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    row = await container.db.fetch_one(
        "SELECT id, object_key FROM papers WHERE id = ? AND session_id = ?",
        (paper_id, session_id),
    )
    if not row:
        raise HTTPException(status_code=404, detail="Paper not found in this session.")
    await delete_paper_and_file(container.db, container.storage, row["id"], row["object_key"])
    return {"deleted": True, "paper_id": paper_id}


@router.post("/session/clear")
async def clear_session(
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    rows = await container.db.fetch_all(
        "SELECT id, object_key FROM papers WHERE session_id = ?", (session_id,)
    )
    for r in rows:
        await delete_paper_and_file(container.db, container.storage, r["id"], r["object_key"])
    return {"cleared": len(rows)}


@router.get("/papers/{paper_id}/pdf")
async def get_paper_pdf(
    paper_id: str,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    row = await container.db.fetch_one(
        "SELECT object_key, filename FROM papers WHERE id = ? AND session_id = ?",
        (paper_id, session_id),
    )
    if not row:
        raise HTTPException(status_code=404, detail="Paper not found in this session.")
    try:
        data = container.storage.read_bytes(row["object_key"])
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Stored PDF file is no longer available.")
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{row["filename"]}"'},
    )
