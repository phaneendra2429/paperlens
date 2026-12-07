from typing import List, Literal, Optional
from pydantic import BaseModel, Field

from .common import PaperCategory, SourceRef


class CategoryPrediction(BaseModel):
    category: PaperCategory
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str
    evidence_refs: List[SourceRef] = Field(default_factory=list)


class ResearchClaim(BaseModel):
    id: str
    claim_text: str
    claim_type: str  # motivation | gap | contribution | method | result | limitation
    source_refs: List[SourceRef] = Field(default_factory=list)
    confidence: float = Field(default=0.9, ge=0.0, le=1.0)


class ResearchStoryGraph(BaseModel):
    motivation: str
    research_gap: str
    contributions: List[str] = Field(default_factory=list)
    methodology_summary: str
    key_results: List[str] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)


class PaperAnalysis(BaseModel):
    paper_id: str
    categories: List[CategoryPrediction] = Field(default_factory=list)
    classification_uncertain: bool = False
    difficulty_estimate: str = "intermediate"  # beginner_friendly | intermediate | advanced
    reading_goal: str
    story: ResearchStoryGraph
    claims: List[ResearchClaim] = Field(default_factory=list)
    key_equations_raw: List[str] = Field(default_factory=list)
    key_numbers: List[str] = Field(default_factory=list)


class PrerequisiteItem(BaseModel):
    topic: str
    tier: Literal["essential", "helpful", "advanced"]
    dependencies: List[str] = Field(default_factory=list)
    first_section_stage: int = Field(default=3, ge=1, le=12)
    short_explanation: str = ""


class PrerequisiteMap(BaseModel):
    essential: List[PrerequisiteItem] = Field(default_factory=list)
    helpful: List[PrerequisiteItem] = Field(default_factory=list)
    advanced: List[PrerequisiteItem] = Field(default_factory=list)
