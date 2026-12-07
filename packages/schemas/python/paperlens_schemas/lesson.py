from typing import Annotated, Any, Dict, List, Literal, Optional, Union
from pydantic import BaseModel, Field

from .analysis import PrerequisiteMap
from .common import ClaimProvenanceLabel, PaperCategory, ReadingLevel, SourceRef


class AnalogyCardBlock(BaseModel):
    type: Literal["analogy_card"] = "analogy_card"
    title: str
    analogy: str
    mapping: Dict[str, str] = Field(default_factory=dict)
    where_analogy_breaks: str
    provenance: ClaimProvenanceLabel = ClaimProvenanceLabel.ILLUSTRATIVE_EXAMPLE


class WorkedExampleBlock(BaseModel):
    type: Literal["worked_example"] = "worked_example"
    title: str
    scenario: str
    steps: List[str] = Field(default_factory=list)
    outcome: str
    provenance: ClaimProvenanceLabel = ClaimProvenanceLabel.ILLUSTRATIVE_EXAMPLE


class DiagramNode(BaseModel):
    id: str
    label: str
    sublabel: Optional[str] = None
    group: Optional[str] = None


class DiagramEdge(BaseModel):
    source: str
    target: str
    label: Optional[str] = None


class DiagramFlowBlock(BaseModel):
    type: Literal["diagram_flow"] = "diagram_flow"
    title: str
    caption: str
    direction: Literal["LR", "TD"] = "LR"
    nodes: List[DiagramNode] = Field(default_factory=list)
    edges: List[DiagramEdge] = Field(default_factory=list)
    provenance: ClaimProvenanceLabel = ClaimProvenanceLabel.SIMPLIFIED_EXPLANATION


class EquationSymbol(BaseModel):
    symbol: str
    meaning: str
    role: str = ""


class EquationWalkthroughBlock(BaseModel):
    type: Literal["equation_walkthrough"] = "equation_walkthrough"
    title: str
    latex: str
    intuition: str
    symbols: List[EquationSymbol] = Field(default_factory=list)
    tiny_example: Optional[str] = None
    assumptions: List[str] = Field(default_factory=list)
    source_refs: List[SourceRef] = Field(default_factory=list)
    provenance: ClaimProvenanceLabel = ClaimProvenanceLabel.SOURCE_CLAIM


class ComparisonTableBlock(BaseModel):
    type: Literal["comparison_table"] = "comparison_table"
    title: str
    columns: List[str] = Field(default_factory=list)
    rows: List[List[str]] = Field(default_factory=list)
    takeaway: Optional[str] = None
    source_refs: List[SourceRef] = Field(default_factory=list)
    provenance: ClaimProvenanceLabel = ClaimProvenanceLabel.SOURCE_CLAIM


class InteractivePositionDemoBlock(BaseModel):
    type: Literal["interactive_position_demo"] = "interactive_position_demo"
    title: str
    description: str
    document_count: int = 20
    default_position: int = 10
    accuracy_curve: List[float] = Field(default_factory=list)
    is_illustrative: bool = True
    provenance: ClaimProvenanceLabel = ClaimProvenanceLabel.ILLUSTRATIVE_EXAMPLE


class MetricCard(BaseModel):
    name: str
    value: str
    baseline: Optional[str] = None
    unit: Optional[str] = None
    interpretation: str
    caveat: Optional[str] = None


class MetricInterpreterBlock(BaseModel):
    type: Literal["metric_interpreter"] = "metric_interpreter"
    title: str
    metrics: List[MetricCard] = Field(default_factory=list)
    source_refs: List[SourceRef] = Field(default_factory=list)
    provenance: ClaimProvenanceLabel = ClaimProvenanceLabel.SOURCE_CLAIM


class CalloutWarningBlock(BaseModel):
    type: Literal["callout_warning"] = "callout_warning"
    severity: Literal["info", "warning", "uncertain"] = "warning"
    title: str
    message: str
    provenance: ClaimProvenanceLabel = ClaimProvenanceLabel.UNCERTAIN_UNAVAILABLE


TeachingBlock = Annotated[
    Union[
        AnalogyCardBlock,
        WorkedExampleBlock,
        DiagramFlowBlock,
        EquationWalkthroughBlock,
        ComparisonTableBlock,
        InteractivePositionDemoBlock,
        MetricInterpreterBlock,
        CalloutWarningBlock,
    ],
    Field(discriminator="type"),
]


class InlineTerm(BaseModel):
    term: str
    short_definition: str
    in_context_example: str = ""
    prerequisite_tier: Literal["essential", "helpful", "advanced"] = "helpful"


class CheckpointQuestion(BaseModel):
    id: str
    prompt: str
    options: List[str] = Field(default_factory=list)
    correct_index: int = 0
    rationale: str
    source_refs: List[SourceRef] = Field(default_factory=list)


class LessonSection(BaseModel):
    id: str
    stage: int = Field(ge=1, le=12)
    module_type: str = "universal"
    is_applicable: bool = True
    not_applicable_reason: Optional[str] = None
    title: str
    learner_question: str
    takeaway: str
    beginner_explanation: str
    conceptual_explanation: str
    technical_detail: str
    teaching_blocks: List[TeachingBlock] = Field(default_factory=list)
    inline_terms: List[InlineTerm] = Field(default_factory=list)
    source_refs: List[SourceRef] = Field(default_factory=list)
    uncertainty_notes: List[str] = Field(default_factory=list)
    checkpoint_questions: List[CheckpointQuestion] = Field(default_factory=list)
    status: Literal["validated", "needs_review", "partial"] = "validated"


class ValidationReport(BaseModel):
    passed: bool = True
    verified_citations: int = 0
    unverified_citations: int = 0
    numeric_warnings: List[str] = Field(default_factory=list)
    stage_warnings: List[str] = Field(default_factory=list)


class LessonDocument(BaseModel):
    schema_version: str = "1.0"
    prompt_version: str = "1.0"
    provider: str = "mock"
    model: str = "mock-v1"
    paper_id: str
    paper_title: str
    paper_types: List[PaperCategory] = Field(default_factory=list)
    classification_uncertain: bool = False
    level: ReadingLevel = ReadingLevel.COMPLETE_BEGINNER
    reading_goal: str = ""
    difficulty_estimate: str = "intermediate"
    anchor_analogy: str = ""
    prerequisites: PrerequisiteMap = Field(default_factory=PrerequisiteMap)
    sections: List[LessonSection] = Field(default_factory=list)
    validation_report: ValidationReport = Field(default_factory=ValidationReport)
    metadata: Dict[str, Any] = Field(default_factory=dict)
