from typing import List, Literal, Optional
from pydantic import BaseModel, Field

from .common import SourceRef


class QuizQuestion(BaseModel):
    id: str
    section_stage: int = Field(ge=1, le=12)
    question_type: Literal["mcq", "short_answer"] = "mcq"
    difficulty: Literal["foundational", "conceptual", "applied"] = "foundational"
    dimension: Literal[
        "factual_recall",
        "causal_explanation",
        "evidence_interpretation",
        "limitations",
        "transfer",
    ] = "factual_recall"
    prompt: str
    options: List[str] = Field(default_factory=list)
    correct_option_index: Optional[int] = None
    expected_answer_rubric: str = ""
    rationale: str = ""
    misconception_note: str = ""
    remediation_stage: int = Field(default=1, ge=1, le=12)
    source_refs: List[SourceRef] = Field(default_factory=list)


class QuizSubmission(BaseModel):
    question_id: str
    selected_option_index: Optional[int] = None
    text_answer: Optional[str] = None


class RubricScore(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    is_correct: bool
    strengths: List[str] = Field(default_factory=list)
    gaps: List[str] = Field(default_factory=list)
    feedback: str
    certainty_note: str = (
        "Automated rubric feedback is an instructional guide, not a formal exam grade."
    )


class QuizFeedback(BaseModel):
    attempt_id: str
    question_id: str
    rubric: RubricScore
    rationale: str
    remediation_stage: int
    source_refs: List[SourceRef] = Field(default_factory=list)


class TeachBackRequest(BaseModel):
    why_written: str
    what_new: str
    how_it_works: str
    what_evidence_shows: str


class QuizAttemptSummary(BaseModel):
    question_id: str
    score: float
    is_correct: bool
    feedback: str
