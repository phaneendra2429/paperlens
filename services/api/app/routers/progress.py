import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from paperlens_schemas.common import ReadingLevel
from services.api.app.reaper import expires_at_iso, utc_now_iso
from services.api.app.session import get_session_id
from services.api.app.state import AppContainer, get_container

router = APIRouter(prefix="/api/v1", tags=["progress"])


class ProgressUpdateRequest(BaseModel):
    current_stage: Optional[int] = Field(default=None, ge=1, le=12)
    completed_stages: Optional[List[int]] = None
    reading_level: Optional[ReadingLevel] = None


@router.get("/dashboard/summary")
async def get_dashboard_summary(
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    papers = await container.db.fetch_all(
        "SELECT id, title, ingest_status, last_opened_at FROM papers WHERE session_id = ? ORDER BY last_opened_at DESC",
        (session_id,),
    )
    if not papers:
        return {
            "papers_uploaded": 0,
            "in_progress": 0,
            "completed": 0,
            "quiz_mastery": None,
            "continue_learning": None,
        }

    in_progress = 0
    completed = 0
    continue_card = None

    for p in papers:
        prog = await container.db.fetch_one(
            "SELECT current_stage, completed_stages_json FROM learning_progress WHERE paper_id = ?",
            (p["id"],),
        )
        done_stages = json.loads(prog["completed_stages_json"]) if prog else []
        cur_stage = prog["current_stage"] if prog else 1
        if len(done_stages) >= 12:
            completed += 1
        elif p["ingest_status"] in {"ready", "needs_review"}:
            in_progress += 1
            if continue_card is None:
                continue_card = {
                    "paper_id": p["id"],
                    "title": p["title"],
                    "current_stage": cur_stage,
                    "completed_count": len(done_stages),
                }

    attempts = await container.db.fetch_all(
        "SELECT score FROM quiz_attempts WHERE session_id = ?", (session_id,)
    )
    mastery = (
        round(sum(float(a["score"]) for a in attempts) / len(attempts), 2)
        if attempts
        else None
    )

    return {
        "papers_uploaded": len(papers),
        "in_progress": in_progress,
        "completed": completed,
        "quiz_mastery": mastery,
        "continue_learning": continue_card,
    }


@router.get("/papers/{paper_id}/progress")
async def get_progress(
    paper_id: str,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    row = await container.db.fetch_one(
        "SELECT * FROM learning_progress WHERE paper_id = ? AND session_id = ?",
        (paper_id, session_id),
    )
    if not row:
        raise HTTPException(status_code=404, detail="Progress not found for this paper.")
    return {
        "paper_id": paper_id,
        "current_stage": row["current_stage"],
        "completed_stages": json.loads(row["completed_stages_json"]),
        "reading_level": row["reading_level"],
        "last_opened_at": row["last_opened_at"],
    }


@router.patch("/papers/{paper_id}/progress")
async def update_progress(
    paper_id: str,
    payload: ProgressUpdateRequest,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    row = await container.db.fetch_one(
        "SELECT * FROM learning_progress WHERE paper_id = ? AND session_id = ?",
        (paper_id, session_id),
    )
    if not row:
        raise HTTPException(status_code=404, detail="Progress not found for this paper.")

    cur = payload.current_stage if payload.current_stage is not None else row["current_stage"]
    done = (
        sorted(set(payload.completed_stages))
        if payload.completed_stages is not None
        else json.loads(row["completed_stages_json"])
    )
    level = payload.reading_level.value if payload.reading_level else row["reading_level"]
    now = utc_now_iso()
    new_exp = expires_at_iso(container.settings.paper_ttl_minutes)

    await container.db.execute(
        """
        UPDATE learning_progress
        SET current_stage = ?, completed_stages_json = ?, reading_level = ?, last_opened_at = ?
        WHERE paper_id = ?
        """,
        (cur, json.dumps(done), level, now, paper_id),
    )
    # Refresh TTL while actively learning
    await container.db.execute(
        "UPDATE papers SET last_opened_at = ?, expires_at = ?, reading_level = ? WHERE id = ?",
        (now, new_exp, level, paper_id),
    )
    return {
        "paper_id": paper_id,
        "current_stage": cur,
        "completed_stages": done,
        "reading_level": level,
        "last_opened_at": now,
    }
