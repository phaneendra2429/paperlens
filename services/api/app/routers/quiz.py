import json
import uuid
from fastapi import APIRouter, Depends, HTTPException

from ai.assess.grader import grade_quiz_answer, grade_teach_back
from paperlens_schemas.assessment import (
    QuizFeedback,
    QuizQuestion,
    QuizSubmission,
    TeachBackRequest,
)
from services.api.app.reaper import utc_now_iso
from services.api.app.session import get_session_id
from services.api.app.state import AppContainer, get_container

router = APIRouter(prefix="/api/v1", tags=["quiz"])


@router.get("/papers/{paper_id}/quiz")
async def get_quiz(
    paper_id: str,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    paper = await container.db.fetch_one(
        "SELECT id, title FROM papers WHERE id = ? AND session_id = ?", (paper_id, session_id)
    )
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found in this session.")
    row = await container.db.fetch_one(
        "SELECT questions_json FROM quizzes WHERE paper_id = ?", (paper_id,)
    )
    if not row:
        raise HTTPException(status_code=404, detail="Quiz not generated yet.")
    questions = json.loads(row["questions_json"])
    attempts = await container.db.fetch_all(
        "SELECT question_id, score, is_correct, feedback_json, attempted_at FROM quiz_attempts WHERE paper_id = ? ORDER BY attempted_at DESC",
        (paper_id,),
    )
    teach_back = await container.db.fetch_one(
        "SELECT payload_json, rubric_json, created_at FROM teach_backs WHERE paper_id = ? ORDER BY created_at DESC LIMIT 1",
        (paper_id,),
    )
    return {
        "paper_id": paper_id,
        "paper_title": paper["title"],
        "questions": questions,
        "attempts": attempts,
        "latest_teach_back": (
            {
                "payload": json.loads(teach_back["payload_json"]),
                "rubric": json.loads(teach_back["rubric_json"]),
                "created_at": teach_back["created_at"],
            }
            if teach_back
            else None
        ),
    }


@router.post("/papers/{paper_id}/quiz/attempts")
async def submit_quiz_attempt(
    paper_id: str,
    payload: QuizSubmission,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    paper = await container.db.fetch_one(
        "SELECT id FROM papers WHERE id = ? AND session_id = ?", (paper_id, session_id)
    )
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found in this session.")
    row = await container.db.fetch_one(
        "SELECT questions_json FROM quizzes WHERE paper_id = ?", (paper_id,)
    )
    if not row:
        raise HTTPException(status_code=404, detail="Quiz not found.")

    questions = [QuizQuestion.model_validate(q) for q in json.loads(row["questions_json"])]
    target_q = next((q for q in questions if q.id == payload.question_id), None)
    if not target_q:
        raise HTTPException(status_code=404, detail="Question not found.")

    rubric, _ = await grade_quiz_answer(
        target_q,
        payload.selected_option_index,
        payload.text_answer,
        container.get_provider(),
    )
    attempt_id = f"att_{uuid.uuid4().hex[:12]}"
    await container.db.execute(
        """
        INSERT INTO quiz_attempts (
            id, paper_id, session_id, question_id, answer_text, selected_option_index,
            score, is_correct, feedback_json, attempted_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            attempt_id,
            paper_id,
            session_id,
            target_q.id,
            payload.text_answer,
            payload.selected_option_index,
            rubric.score,
            1 if rubric.is_correct else 0,
            rubric.model_dump_json(),
            utc_now_iso(),
        ),
    )

    return QuizFeedback(
        attempt_id=attempt_id,
        question_id=target_q.id,
        rubric=rubric,
        rationale=target_q.rationale,
        remediation_stage=target_q.remediation_stage,
        source_refs=target_q.source_refs,
    )


@router.post("/papers/{paper_id}/quiz/teach-back")
async def submit_teach_back(
    paper_id: str,
    payload: TeachBackRequest,
    session_id: str = Depends(get_session_id),
    container: AppContainer = Depends(get_container),
):
    paper = await container.db.fetch_one(
        "SELECT id, title FROM papers WHERE id = ? AND session_id = ?", (paper_id, session_id)
    )
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found in this session.")

    rubric, _ = await grade_teach_back(
        paper["title"], payload, container.get_provider()
    )
    tb_id = f"tb_{uuid.uuid4().hex[:12]}"
    await container.db.execute(
        """
        INSERT INTO teach_backs (id, paper_id, session_id, payload_json, rubric_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            tb_id,
            paper_id,
            session_id,
            payload.model_dump_json(),
            rubric.model_dump_json(),
            utc_now_iso(),
        ),
    )
    return {"id": tb_id, "rubric": rubric}
