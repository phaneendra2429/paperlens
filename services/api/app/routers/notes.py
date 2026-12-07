import json
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from paperlens_schemas.lesson import LessonDocument
from services.api.app.reaper import utc_now_iso
from services.api.app.session import get_session_id
from services.api.app.state import AppContainer, get_container

router = APIRouter(prefix="/api/v1", tags=["notes"])


class NoteCreateRequest(BaseModel):
    section_stage: int = Field(default=1, ge=1, le=12)
    page_number: Optional[int] = Field(default=None, ge=1)
    content: str = Field(min_length=1, max_length=4000)


@router.get("/papers/{paper_id}/notes")
async def list_notes(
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
        "SELECT id, section_stage, page_number, content, created_at FROM notes WHERE paper_id = ? ORDER BY created_at DESC",
        (paper_id,),
    )
    return {"notes": rows}


@router.post("/papers/{paper_id}/notes")
async def create_note(
    paper_id: str,
    payload: NoteCreateRequest,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    paper = await container.db.fetch_one(
        "SELECT id FROM papers WHERE id = ? AND session_id = ?", (paper_id, session_id)
    )
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found in this session.")
    note_id = f"note_{uuid.uuid4().hex[:12]}"
    now = utc_now_iso()
    await container.db.execute(
        """
        INSERT INTO notes (id, paper_id, session_id, section_stage, page_number, content, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (note_id, paper_id, session_id, payload.section_stage, payload.page_number, payload.content, now),
    )
    return {
        "id": note_id,
        "section_stage": payload.section_stage,
        "page_number": payload.page_number,
        "content": payload.content,
        "created_at": now,
    }


@router.delete("/papers/{paper_id}/notes/{note_id}")
async def delete_note(
    paper_id: str,
    note_id: str,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    deleted = await container.db.execute(
        "DELETE FROM notes WHERE id = ? AND paper_id = ? AND session_id = ?",
        (note_id, paper_id, session_id),
    )
    if not deleted:
        raise HTTPException(status_code=404, detail="Note not found.")
    return {"deleted": True}


@router.get("/papers/{paper_id}/export")
async def export_study_pack(
    paper_id: str,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    paper = await container.db.fetch_one(
        "SELECT * FROM papers WHERE id = ? AND session_id = ?", (paper_id, session_id)
    )
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found in this session.")

    lesson_row = await container.db.fetch_one(
        "SELECT lesson_json FROM lessons WHERE paper_id = ?", (paper_id,)
    )
    notes = await container.db.fetch_all(
        "SELECT section_stage, page_number, content, created_at FROM notes WHERE paper_id = ? ORDER BY section_stage ASC",
        (paper_id,),
    )
    attempts = await container.db.fetch_all(
        "SELECT question_id, score, is_correct, feedback_json FROM quiz_attempts WHERE paper_id = ?",
        (paper_id,),
    )
    teach_back = await container.db.fetch_one(
        "SELECT payload_json, rubric_json FROM teach_backs WHERE paper_id = ? ORDER BY created_at DESC LIMIT 1",
        (paper_id,),
    )

    lines = [
        f"# PaperLens Study Pack — {paper['title']}",
        "",
        f"- **Source file:** {paper['filename']} ({paper['page_count']} pages)",
        f"- **Difficulty:** {paper['difficulty_estimate']}",
        "",
    ]

    if lesson_row:
        lesson = LessonDocument.model_validate_json(lesson_row["lesson_json"])
        lines.append("## Prerequisites")
        lines.append(
            "- **Essential:** " + ", ".join(p.topic for p in lesson.prerequisites.essential)
        )
        lines.append(
            "- **Helpful:** " + ", ".join(p.topic for p in lesson.prerequisites.helpful)
        )
        lines.append(
            "- **Advanced:** " + ", ".join(p.topic for p in lesson.prerequisites.advanced)
        )
        lines.append("")
        lines.append(f"> **Anchor Analogy:** {lesson.anchor_analogy}")
        lines.append("")
        lines.append("## 12-Stage Guided Lesson")
        for sec in lesson.sections:
            lines.append(f"### Stage {sec.stage}: {sec.title}")
            lines.append(f"**Takeaway:** {sec.takeaway}")
            lines.append("")
            lines.append(sec.beginner_explanation)
            if sec.source_refs:
                cites = ", ".join(f"p.{r.page_number}" for r in sec.source_refs)
                lines.append(f"\n*Sources: {cites}*")
            if sec.uncertainty_notes:
                lines.append("\n*Caveats:* " + " | ".join(sec.uncertainty_notes))
            lines.append("")

    if notes:
        lines.append("## Personal Notes")
        for n in notes:
            page_str = f" (p.{n['page_number']})" if n["page_number"] else ""
            lines.append(f"- **Stage {n['section_stage']}{page_str}:** {n['content']}")
        lines.append("")

    if attempts:
        lines.append("## Knowledge Check Results")
        for a in attempts:
            fb = json.loads(a["feedback_json"])
            status = "Correct" if a["is_correct"] else "Needs Review"
            lines.append(f"- **{a['question_id']}** ({status}, score {a['score']}): {fb.get('feedback', '')}")
        lines.append("")

    if teach_back:
        tb_pay = json.loads(teach_back["payload_json"])
        tb_rub = json.loads(teach_back["rubric_json"])
        lines.append("## Teach-Back Reflection")
        lines.append(f"- **Why written:** {tb_pay.get('why_written', '')}")
        lines.append(f"- **What is new:** {tb_pay.get('what_new', '')}")
        lines.append(f"- **How it works:** {tb_pay.get('how_it_works', '')}")
        lines.append(f"- **What evidence shows:** {tb_pay.get('what_evidence_shows', '')}")
        lines.append(f"- **Feedback (Score {tb_rub.get('score')}):** {tb_rub.get('feedback', '')}")
        lines.append("")

    md_content = "\n".join(lines)
    safe_name = paper["id"]
    return Response(
        content=md_content,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}_study_pack.md"'},
    )
