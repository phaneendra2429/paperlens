import json
import uuid
from fastapi import APIRouter, Depends, HTTPException, Request

from ai.tutor.grounded_tutor import answer_tutor_question
from paperlens_schemas.extraction import ParsedPaper
from paperlens_schemas.lesson import LessonDocument
from paperlens_schemas.tutor import TutorRequest
from services.api.app.reaper import utc_now_iso
from services.api.app.session import get_session_id, rate_limiter
from services.api.app.state import AppContainer, get_container

router = APIRouter(prefix="/api/v1", tags=["tutor"])


@router.get("/papers/{paper_id}/tutor")
async def get_tutor_history(
    paper_id: str,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    paper = await container.db.fetch_one(
        "SELECT id FROM papers WHERE id = ? AND session_id = ?", (paper_id, session_id)
    )
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found in this session.")
    rows = await container.db.fetch_all(
        "SELECT id, section_stage, role, content, citations_json, created_at FROM tutor_messages WHERE paper_id = ? ORDER BY created_at ASC",
        (paper_id,),
    )
    return {
        "messages": [
            {
                "id": r["id"],
                "section_stage": r["section_stage"],
                "role": r["role"],
                "content": r["content"],
                "citations": json.loads(r["citations_json"]),
                "created_at": r["created_at"],
            }
            for r in rows
        ]
    }


@router.post("/papers/{paper_id}/tutor")
async def ask_tutor(
    paper_id: str,
    request: Request,
    payload: TutorRequest,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    if container.settings.rate_limit_enabled:
        client_ip = request.client.host if request.client else "unknown"
        rate_limiter.check(
            f"tutor:{client_ip}:{session_id}",
            container.settings.rate_limit_tutor_per_hour,
        )

    paper = await container.db.fetch_one(
        "SELECT id FROM papers WHERE id = ? AND session_id = ?", (paper_id, session_id)
    )
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found in this session.")

    lesson_row = await container.db.fetch_one(
        "SELECT lesson_json FROM lessons WHERE paper_id = ?", (paper_id,)
    )
    parsed_row = await container.db.fetch_one(
        "SELECT parsed_json FROM parsed_papers WHERE paper_id = ?", (paper_id,)
    )
    if not lesson_row or not parsed_row:
        raise HTTPException(status_code=404, detail="Paper lesson is not ready yet.")

    lesson = LessonDocument.model_validate_json(lesson_row["lesson_json"])
    parsed = ParsedPaper.model_validate_json(parsed_row["parsed_json"])
    section = next(
        (s for s in lesson.sections if s.stage == payload.section_stage),
        lesson.sections[0],
    )

    resp, _ = await answer_tutor_question(
        question=payload.question,
        section=section,
        parsed=parsed,
        reading_level=payload.reading_level,
        provider=container.get_provider(),
    )

    now = utc_now_iso()
    await container.db.execute(
        """
        INSERT INTO tutor_messages (id, paper_id, session_id, section_stage, role, content, citations_json, created_at)
        VALUES (?, ?, ?, ?, 'user', ?, '[]', ?)
        """,
        (f"tm_{uuid.uuid4().hex[:12]}", paper_id, session_id, payload.section_stage, payload.question, now),
    )
    await container.db.execute(
        """
        INSERT INTO tutor_messages (id, paper_id, session_id, section_stage, role, content, citations_json, created_at)
        VALUES (?, ?, ?, ?, 'assistant', ?, ?, ?)
        """,
        (
            f"tm_{uuid.uuid4().hex[:12]}",
            paper_id,
            session_id,
            payload.section_stage,
            resp.answer,
            json.dumps([c.model_dump() for c in resp.citations]),
            utc_now_iso(),
        ),
    )

    return resp
