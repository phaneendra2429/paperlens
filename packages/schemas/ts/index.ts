export type PaperCategory =
  | "new_architecture"
  | "improvement_optimization"
  | "training_algorithm"
  | "benchmark_dataset"
  | "evaluation_diagnostic"
  | "survey_review"
  | "theoretical"
  | "applied_domain"
  | "position_conceptual"
  | "replication_negative";

export type ReadingLevel = "complete_beginner" | "ai_ml_basics" | "technical";

export type JobStatus =
  | "queued"
  | "validating"
  | "extracting"
  | "analyzing"
  | "planning"
  | "generating"
  | "verifying"
  | "ready"
  | "needs_review"
  | "failed";

export type ClaimProvenanceLabel =
  | "source_claim"
  | "simplified_explanation"
  | "illustrative_example"
  | "external_context"
  | "uncertain_unavailable";

export interface BoundingBox {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}

export interface SourceRef {
  block_id: string;
  page_number: number;
  quote: string;
  bounding_box?: BoundingBox | null;
  is_approximate: boolean;
}

export interface PrerequisiteItem {
  topic: string;
  tier: "essential" | "helpful" | "advanced";
  dependencies: string[];
  first_section_stage: number;
  short_explanation: string;
}

export interface PrerequisiteMap {
  essential: PrerequisiteItem[];
  helpful: PrerequisiteItem[];
  advanced: PrerequisiteItem[];
}

export interface AnalogyCardBlock {
  type: "analogy_card";
  title: string;
  analogy: string;
  mapping: Record<string, string>;
  where_analogy_breaks: string;
  provenance: ClaimProvenanceLabel;
}

export interface WorkedExampleBlock {
  type: "worked_example";
  title: string;
  scenario: string;
  steps: string[];
  outcome: string;
  provenance: ClaimProvenanceLabel;
}

export interface DiagramNode {
  id: string;
  label: string;
  sublabel?: string | null;
  group?: string | null;
}

export interface DiagramEdge {
  source: string;
  target: string;
  label?: string | null;
}

export interface DiagramFlowBlock {
  type: "diagram_flow";
  title: string;
  caption: string;
  direction: "LR" | "TD";
  nodes: DiagramNode[];
  edges: DiagramEdge[];
  provenance: ClaimProvenanceLabel;
}

export interface EquationSymbol {
  symbol: string;
  meaning: string;
  role: string;
}

export interface EquationWalkthroughBlock {
  type: "equation_walkthrough";
  title: string;
  latex: string;
  intuition: string;
  symbols: EquationSymbol[];
  tiny_example?: string | null;
  assumptions: string[];
  source_refs: SourceRef[];
  provenance: ClaimProvenanceLabel;
}

export interface ComparisonTableBlock {
  type: "comparison_table";
  title: string;
  columns: string[];
  rows: string[][];
  takeaway?: string | null;
  source_refs: SourceRef[];
  provenance: ClaimProvenanceLabel;
}

export interface InteractivePositionDemoBlock {
  type: "interactive_position_demo";
  title: string;
  description: string;
  document_count: number;
  default_position: number;
  accuracy_curve: number[];
  is_illustrative: boolean;
  provenance: ClaimProvenanceLabel;
}

export interface MetricCard {
  name: string;
  value: string;
  baseline?: string | null;
  unit?: string | null;
  interpretation: string;
  caveat?: string | null;
}

export interface MetricInterpreterBlock {
  type: "metric_interpreter";
  title: string;
  metrics: MetricCard[];
  source_refs: SourceRef[];
  provenance: ClaimProvenanceLabel;
}

export interface CalloutWarningBlock {
  type: "callout_warning";
  severity: "info" | "warning" | "uncertain";
  title: string;
  message: string;
  provenance: ClaimProvenanceLabel;
}

export type TeachingBlock =
  | AnalogyCardBlock
  | WorkedExampleBlock
  | DiagramFlowBlock
  | EquationWalkthroughBlock
  | ComparisonTableBlock
  | InteractivePositionDemoBlock
  | MetricInterpreterBlock
  | CalloutWarningBlock;

export interface InlineTerm {
  term: string;
  short_definition: string;
  in_context_example: string;
  prerequisite_tier: "essential" | "helpful" | "advanced";
}

export interface CheckpointQuestion {
  id: string;
  prompt: string;
  options: string[];
  correct_index: number;
  rationale: string;
  source_refs: SourceRef[];
}

export interface LessonSection {
  id: string;
  stage: number;
  module_type: string;
  is_applicable: boolean;
  not_applicable_reason?: string | null;
  title: string;
  learner_question: string;
  takeaway: string;
  beginner_explanation: string;
  conceptual_explanation: string;
  technical_detail: string;
  teaching_blocks: TeachingBlock[];
  inline_terms: InlineTerm[];
  source_refs: SourceRef[];
  uncertainty_notes: string[];
  checkpoint_questions: CheckpointQuestion[];
  status: "validated" | "needs_review" | "partial";
}

export interface ValidationReport {
  passed: boolean;
  verified_citations: number;
  unverified_citations: number;
  numeric_warnings: string[];
  stage_warnings: string[];
}

export interface LessonDocument {
  schema_version: string;
  prompt_version: string;
  provider: string;
  model: string;
  paper_id: string;
  paper_title: string;
  paper_types: PaperCategory[];
  classification_uncertain: boolean;
  level: ReadingLevel;
  reading_goal: string;
  difficulty_estimate: string;
  anchor_analogy: string;
  prerequisites: PrerequisiteMap;
  sections: LessonSection[];
  validation_report: ValidationReport;
  metadata: Record<string, unknown>;
}

export interface QuizQuestion {
  id: string;
  section_stage: number;
  question_type: "mcq" | "short_answer";
  difficulty: "foundational" | "conceptual" | "applied";
  dimension:
    | "factual_recall"
    | "causal_explanation"
    | "evidence_interpretation"
    | "limitations"
    | "transfer";
  prompt: string;
  options: string[];
  correct_option_index?: number | null;
  expected_answer_rubric: string;
  rationale: string;
  misconception_note: string;
  remediation_stage: number;
  source_refs: SourceRef[];
}

export interface RubricScore {
  score: number;
  is_correct: boolean;
  strengths: string[];
  gaps: string[];
  feedback: string;
  certainty_note: string;
}

export interface QuizFeedback {
  attempt_id: string;
  question_id: string;
  rubric: RubricScore;
  rationale: string;
  remediation_stage: number;
  source_refs: SourceRef[];
}

export interface TutorCitation {
  page_number: number;
  block_id: string;
  quote: string;
  source_ref?: SourceRef | null;
}

export interface TutorResponse {
  answer: string;
  citations: TutorCitation[];
  insufficient_evidence: boolean;
  distinguishes_general_knowledge: boolean;
  confidence_note: string;
}

export interface PaperSummary {
  id: string;
  filename: string;
  title: string;
  authors: string[];
  year?: string | null;
  abstract?: string | null;
  page_count: number;
  ingest_status: JobStatus;
  parse_quality: string;
  categories: { category: PaperCategory; confidence: number; rationale: string }[];
  difficulty_estimate: string;
  reading_level: ReadingLevel;
  completed_stages: number[];
  current_stage: number;
  quiz_mastery?: number | null;
  expires_at: string;
  created_at: string;
  last_opened_at: string;
}
