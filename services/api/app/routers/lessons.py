from typing import Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from ai.explain.section_generator import generate_targeted_explanation
from paperlens_schemas.extraction import ParsedPaper
from paperlens_schemas.lesson import LessonDocument
from services.api.app.session import get_session_id, rate_limiter
from services.api.app.state import AppContainer, get_container

router = APIRouter(prefix="/api/v1", tags=["lessons"])


class ExplainRequest(BaseModel):
    mode: Literal["simpler_analogy", "more_technical", "explain_term", "explain_equation"]
    term: Optional[str] = None


@router.get("/papers/{paper_id}/lesson")
async def get_lesson(
    paper_id: str,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    paper = await container.db.fetch_one(
        "SELECT id FROM papers WHERE id = ? AND session_id = ?", (paper_id, session_id)
    )
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found in this session.")
    row = await container.db.fetch_one(
        "SELECT lesson_json FROM lessons WHERE paper_id = ?", (paper_id,)
    )
    if not row:
        raise HTTPException(status_code=404, detail="Lesson is not ready yet.")
    return LessonDocument.model_validate_json(row["lesson_json"])


@router.get("/papers/{paper_id}/sections/{section_id}")
async def get_section(
    paper_id: str,
    section_id: str,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    lesson = await get_lesson(paper_id, session_id=session_id, container=container)
    for sec in lesson.sections:
        if sec.id == section_id:
            return sec
    raise HTTPException(status_code=404, detail="Section not found.")


@router.post("/papers/{paper_id}/sections/{section_id}/explain")
async def explain_section_targeted(
    paper_id: str,
    section_id: str,
    request: Request,
    payload: ExplainRequest,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    if container.settings.rate_limit_enabled:
        client_ip = request.client.host if request.client else "unknown"
        rate_limiter.check(
            f"tutor:{client_ip}:{session_id}",
            container.settings.rate_limit_tutor_per_hour,
        )

    lesson = await get_lesson(paper_id, session_id=session_id, container=container)
    target_sec = next((s for s in lesson.sections if s.id == section_id), None)
    if not target_sec:
        raise HTTPException(status_code=404, detail="Section not found.")

    parsed_row = await container.db.fetch_one(
        "SELECT parsed_json FROM parsed_papers WHERE paper_id = ?", (paper_id,)
    )
    if not parsed_row:
        raise HTTPException(status_code=404, detail="Parsed paper data not found.")
    parsed = ParsedPaper.model_validate_json(parsed_row["parsed_json"])

    text, meta = await generate_targeted_explanation(
        payload.mode,
        target_sec,
        parsed,
        container.get_provider(),
        term=payload.term,
    )
    return {
        "mode": payload.mode,
        "section_id": section_id,
        "explanation": text,
        "provider": meta.provider_name,
        "model": meta.model_name,
    }
