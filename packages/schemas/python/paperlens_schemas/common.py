from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class PaperCategory(str, Enum):
    NEW_ARCHITECTURE = "new_architecture"
    IMPROVEMENT_OPTIMIZATION = "improvement_optimization"
    TRAINING_ALGORITHM = "training_algorithm"
    BENCHMARK_DATASET = "benchmark_dataset"
    EVALUATION_DIAGNOSTIC = "evaluation_diagnostic"
    SURVEY_REVIEW = "survey_review"
    THEORETICAL = "theoretical"
    APPLIED_DOMAIN = "applied_domain"
    POSITION_CONCEPTUAL = "position_conceptual"
    REPLICATION_NEGATIVE = "replication_negative"


class ReadingLevel(str, Enum):
    COMPLETE_BEGINNER = "complete_beginner"
    AI_ML_BASICS = "ai_ml_basics"
    TECHNICAL = "technical"


class JobStatus(str, Enum):
    QUEUED = "queued"
    VALIDATING = "validating"
    EXTRACTING = "extracting"
    ANALYZING = "analyzing"
    PLANNING = "planning"
    GENERATING = "generating"
    VERIFYING = "verifying"
    READY = "ready"
    NEEDS_REVIEW = "needs_review"
    FAILED = "failed"


class ClaimProvenanceLabel(str, Enum):
    SOURCE_CLAIM = "source_claim"
    SIMPLIFIED_EXPLANATION = "simplified_explanation"
    ILLUSTRATIVE_EXAMPLE = "illustrative_example"
    EXTERNAL_CONTEXT = "external_context"
    UNCERTAIN_UNAVAILABLE = "uncertain_unavailable"


class BoundingBox(BaseModel):
    """Normalized [0..1] bounding box relative to page width and height."""
    x0: float = Field(ge=0.0, le=1.0)
    y0: float = Field(ge=0.0, le=1.0)
    x1: float = Field(ge=0.0, le=1.0)
    y1: float = Field(ge=0.0, le=1.0)


class SourceRef(BaseModel):
    block_id: str
    page_number: int = Field(ge=1)
    quote: str = ""
    bounding_box: Optional[BoundingBox] = None
    is_approximate: bool = False
