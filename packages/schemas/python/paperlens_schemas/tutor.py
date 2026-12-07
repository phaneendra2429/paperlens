from typing import List, Optional
from pydantic import BaseModel, Field

from .common import SourceRef


class TutorCitation(BaseModel):
    page_number: int = Field(ge=1)
    block_id: str = ""
    quote: str = ""
    source_ref: Optional[SourceRef] = None


class TutorRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    section_stage: int = Field(default=1, ge=1, le=12)
    reading_level: str = "complete_beginner"


class TutorResponse(BaseModel):
    answer: str
    citations: List[TutorCitation] = Field(default_factory=list)
    insufficient_evidence: bool = False
    distinguishes_general_knowledge: bool = False
    confidence_note: str = ""
