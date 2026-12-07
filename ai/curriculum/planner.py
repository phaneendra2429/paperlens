from dataclasses import dataclass
from typing import Dict, List

from ai.providers.base import LLMProvider, ProviderMetadata
from paperlens_schemas.analysis import PaperAnalysis, PrerequisiteItem, PrerequisiteMap
from paperlens_schemas.common import PaperCategory
from paperlens_schemas.extraction import ParsedPaper

# Maps primary paper category -> adaptive module types for Stages 7, 8, and 9
CATEGORY_MODULE_REGISTRY: Dict[PaperCategory, Dict[str, str]] = {
    PaperCategory.NEW_ARCHITECTURE: {
        "stage_7": "architecture_overview",
        "stage_8": "component_dataflow",
        "stage_9": "ablation_and_baselines",
    },
    PaperCategory.IMPROVEMENT_OPTIMIZATION: {
        "stage_7": "bottleneck_comparison",
        "stage_8": "optimization_mechanism",
        "stage_9": "speed_resource_tradeoffs",
    },
    PaperCategory.TRAINING_ALGORITHM: {
        "stage_7": "training_objective",
        "stage_8": "algorithm_walkthrough",
        "stage_9": "convergence_and_fairness",
    },
    PaperCategory.BENCHMARK_DATASET: {
        "stage_7": "dataset_curation",
        "stage_8": "task_and_leakage_design",
        "stage_9": "coverage_and_validity",
    },
    PaperCategory.EVALUATION_DIAGNOSTIC: {
        "stage_7": "experimental_workflow",
        "stage_8": "controlled_variables",
        "stage_9": "diagnostic_evidence",
    },
    PaperCategory.SURVEY_REVIEW: {
        "stage_7": "selection_methodology",
        "stage_8": "field_taxonomy",
        "stage_9": "literature_synthesis",
    },
    PaperCategory.THEORETICAL: {
        "stage_7": "definitions_and_assumptions",
        "stage_8": "proof_pathway",
        "stage_9": "scope_and_counterexamples",
    },
    PaperCategory.APPLIED_DOMAIN: {
        "stage_7": "domain_workflow",
        "stage_8": "domain_adaptation",
        "stage_9": "external_validity_safety",
    },
    PaperCategory.POSITION_CONCEPTUAL: {
        "stage_7": "argument_framework",
        "stage_8": "thesis_and_counterarguments",
        "stage_9": "evidence_and_reasoning",
    },
    PaperCategory.REPLICATION_NEGATIVE: {
        "stage_7": "replication_setup",
        "stage_8": "deviations_analysis",
        "stage_9": "contradictory_evidence",
    },
}


@dataclass
class LearningPlan:
    primary_category: PaperCategory
    module_map: Dict[str, str]
    prerequisites: PrerequisiteMap
    anchor_analogy: str


async def build_learning_plan(
    parsed: ParsedPaper,
    analysis: PaperAnalysis,
    provider: LLMProvider,
) -> tuple[LearningPlan, ProviderMetadata]:
    primary_cat = (
        analysis.categories[0].category
        if analysis.categories
        else PaperCategory.EVALUATION_DIAGNOSTIC
    )
    module_map = CATEGORY_MODULE_REGISTRY.get(
        primary_cat, CATEGORY_MODULE_REGISTRY[PaperCategory.EVALUATION_DIAGNOSTIC]
    )

    if provider.name != "mock":
        messages = [
            {
                "role": "system",
                "content": (
                    "Create a PrerequisiteMap for this specific research paper. "
                    "Output topic NAMES with brief on-demand definitions and dependencies. "
                    "Limit 'essential' to 4-6 items. Do NOT dump generic ML vocabulary."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Paper title: {parsed.quality.detected_title or parsed.filename}\n"
                    f"Categories: {[c.category.value for c in analysis.categories]}\n"
                    f"Motivation: {analysis.story.motivation}\n"
                    f"Method: {analysis.story.methodology_summary}"
                ),
            },
        ]
        prereq_map, meta = await provider.generate_structured(
            messages, PrerequisiteMap, stage="plan_curriculum"
        )
    else:
        prereq_map = _build_mock_prerequisites(parsed, primary_cat)
        meta = ProviderMetadata(provider_name="mock", model_name="paperlens-mock-v1")

    anchor = _choose_anchor_analogy(primary_cat)
    return (
        LearningPlan(
            primary_category=primary_cat,
            module_map=module_map,
            prerequisites=prereq_map,
            anchor_analogy=anchor,
        ),
        meta,
    )


def _choose_anchor_analogy(cat: PaperCategory) -> str:
    analogies = {
        PaperCategory.EVALUATION_DIAGNOSTIC: (
            "Searching for a single specific receipt inside a 20-page folder of papers—"
            "people remember the first and last pages best and often skip the middle."
        ),
        PaperCategory.NEW_ARCHITECTURE: (
            "Redesigning a kitchen assembly line so ingredients move directly between stations "
            "instead of passing through one crowded bottleneck."
        ),
        PaperCategory.IMPROVEMENT_OPTIMIZATION: (
            "Replacing a heavy delivery truck with an express courier van that carries the same "
            "packages using half the fuel."
        ),
        PaperCategory.SURVEY_REVIEW: (
            "Drawing a subway map of a sprawling city so newcomers can see which neighborhoods connect."
        ),
        PaperCategory.THEORETICAL: (
            "Checking the load-bearing math on a bridge blueprint before any steel is poured."
        ),
    }
    return analogies.get(
        cat,
        "Testing a new recipe step-by-step against a familiar dish so you can tell which ingredient actually changed the taste.",
    )


def _build_mock_prerequisites(parsed: ParsedPaper, cat: PaperCategory) -> PrerequisiteMap:
    text = " ".join(b.text.lower() for b in parsed.blocks[:30])

    essential: List[PrerequisiteItem] = [
        PrerequisiteItem(
            topic="Research Problem & Baseline",
            tier="essential",
            dependencies=[],
            first_section_stage=3,
            short_explanation="A baseline is the existing standard method that a new idea is compared against.",
        ),
        PrerequisiteItem(
            topic="Controlled Comparison",
            tier="essential",
            dependencies=["Research Problem & Baseline"],
            first_section_stage=7,
            short_explanation="Changing only one factor at a time so we know what actually caused a difference.",
        ),
    ]
    if "language model" in text or "llm" in text or "context" in text or "token" in text:
        essential.extend(
            [
                PrerequisiteItem(
                    topic="Large Language Models (LLMs)",
                    tier="essential",
                    dependencies=[],
                    first_section_stage=1,
                    short_explanation="AI systems trained on text to predict and generate language responses.",
                ),
                PrerequisiteItem(
                    topic="Context Window",
                    tier="essential",
                    dependencies=["Large Language Models (LLMs)"],
                    first_section_stage=3,
                    short_explanation="The maximum amount of text (working memory) a model can read at one time.",
                ),
            ]
        )
    else:
        essential.extend(
            [
                PrerequisiteItem(
                    topic="Model Inputs & Outputs",
                    tier="essential",
                    dependencies=[],
                    first_section_stage=7,
                    short_explanation="What information goes into the system and what prediction or result comes out.",
                ),
                PrerequisiteItem(
                    topic="Evaluation Metrics",
                    tier="essential",
                    dependencies=["Research Problem & Baseline"],
                    first_section_stage=9,
                    short_explanation="A numeric yardstick used to measure how well a method performs.",
                ),
            ]
        )

    helpful = [
        PrerequisiteItem(
            topic="Statistical Variance & Sample Size",
            tier="helpful",
            dependencies=["Evaluation Metrics"],
            first_section_stage=9,
            short_explanation="Why testing on many examples gives more trustworthy results than a single test.",
        ),
        PrerequisiteItem(
            topic="Ablation Study",
            tier="helpful",
            dependencies=["Controlled Comparison"],
            first_section_stage=9,
            short_explanation="Removing one piece of a system at a time to see how much that piece matters.",
        ),
    ]

    advanced = [
        PrerequisiteItem(
            topic="Attention / Positional Weighting"
            if cat in {PaperCategory.EVALUATION_DIAGNOSTIC, PaperCategory.NEW_ARCHITECTURE}
            else "Formal Complexity & Assumptions",
            tier="advanced",
            dependencies=[],
            first_section_stage=8,
            short_explanation="Internal mechanism governing how models weight information across positions or steps.",
        )
    ]

    return PrerequisiteMap(essential=essential, helpful=helpful, advanced=advanced)
