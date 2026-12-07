from typing import List
from pydantic import BaseModel

from ai.providers.base import LLMProvider, ProviderMetadata
from paperlens_schemas.analysis import PaperAnalysis
from paperlens_schemas.assessment import QuizQuestion
from paperlens_schemas.lesson import LessonDocument


class _QuizBankWrapper(BaseModel):
    questions: List[QuizQuestion]


async def generate_quiz_bank(
    lesson: LessonDocument,
    analysis: PaperAnalysis,
    provider: LLMProvider,
) -> tuple[List[QuizQuestion], ProviderMetadata]:
    if provider.name != "mock":
        section_summaries = "\n".join(
            f"Stage {s.stage} ({s.title}): {s.takeaway}" for s in lesson.sections
        )
        messages = [
            {
                "role": "system",
                "content": (
                    "Generate 8 high-quality assessment questions (6 MCQ + 2 short_answer) "
                    "spanning factual_recall, causal_explanation, evidence_interpretation, "
                    "limitations, and transfer. Every MCQ must have 4 options and a unique "
                    "correct_option_index (0..3). Tie every question to its remediation_stage."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Paper: {lesson.paper_title}\n"
                    f"Sections:\n{section_summaries}\n"
                    f"Story: {analysis.story.model_dump_json()}"
                ),
            },
        ]
        wrapped, meta = await provider.generate_structured(
            messages, _QuizBankWrapper, stage="make_quiz"
        )
        return wrapped.questions, meta

    title = lesson.paper_title
    mot_refs = lesson.sections[2].source_refs if len(lesson.sections) > 2 else []
    meth_refs = lesson.sections[6].source_refs if len(lesson.sections) > 6 else []
    res_refs = lesson.sections[8].source_refs if len(lesson.sections) > 8 else []
    lim_refs = lesson.sections[9].source_refs if len(lesson.sections) > 9 else []

    questions = [
        QuizQuestion(
            id="q_01",
            section_stage=3,
            question_type="mcq",
            difficulty="foundational",
            dimension="factual_recall",
            prompt=f"What core problem motivated the authors to write '{title}'?",
            options=[
                analysis.story.motivation[:140] or "Understanding a critical system failure mode under realistic conditions",
                "Replacing all human researchers with automated code compilers",
                "Reducing PDF file sizes for academic publishing",
                "Proving that baselines are never useful",
            ],
            correct_option_index=0,
            rationale="Stage 3 (Motivation) captures the practical problem the authors set out to address.",
            misconception_note="Check the difference between the problem motivation and implementation details.",
            remediation_stage=3,
            source_refs=mot_refs,
        ),
        QuizQuestion(
            id="q_02",
            section_stage=5,
            question_type="mcq",
            difficulty="foundational",
            dimension="causal_explanation",
            prompt="Why is identifying the 'research gap' important before looking at the authors' method?",
            options=[
                "It clarifies what existing approaches failed to answer or isolate",
                "It guarantees the paper's method has zero limitations",
                "It replaces the need for experimental evidence",
                "It lists the authors' institutional affiliations",
            ],
            correct_option_index=0,
            rationale="The research gap explains why existing work was insufficient and what specific unknown this paper targets.",
            remediation_stage=5,
            source_refs=mot_refs,
        ),
        QuizQuestion(
            id="q_03",
            section_stage=7,
            question_type="mcq",
            difficulty="conceptual",
            dimension="causal_explanation",
            prompt="In a controlled study like this one, why do researchers vary one factor while holding others constant?",
            options=[
                "So observed changes in output can be attributed to that specific factor rather than confounders",
                "To make the experiments run slower on purpose",
                "To avoid comparing against any baseline",
                "To hide missing data in the appendix",
            ],
            correct_option_index=0,
            rationale="Holding confounding variables fixed isolates cause-and-effect in the methodology.",
            remediation_stage=7,
            source_refs=meth_refs,
        ),
        QuizQuestion(
            id="q_04",
            section_stage=9,
            question_type="mcq",
            difficulty="conceptual",
            dimension="evidence_interpretation",
            prompt="When reading the paper's reported results, what makes a headline number trustworthy?",
            options=[
                "Seeing the exact baseline, metric definition, and test conditions in the source",
                "Seeing a large percentage without any comparison",
                "Assuming an analogy proves the numerical result",
                "Ignoring sample size and variance",
            ],
            correct_option_index=0,
            rationale="Metrics only have meaning when tied to their baseline, denominator, and experimental setup.",
            remediation_stage=9,
            source_refs=res_refs,
        ),
        QuizQuestion(
            id="q_05",
            section_stage=10,
            question_type="mcq",
            difficulty="conceptual",
            dimension="limitations",
            prompt="Which statement best reflects how to interpret a research paper's limitations?",
            options=[
                "Findings apply within the tested scope and assumptions; outside that scope they must be re-verified",
                "Any limitation means the entire paper is invalid",
                "Limitations only matter if the paper has no figures",
                "Authors always test every possible real-world deployment",
            ],
            correct_option_index=0,
            rationale="Limitations define the boundary conditions of the evidence, not total failure.",
            remediation_stage=10,
            source_refs=lim_refs,
        ),
        QuizQuestion(
            id="q_06",
            section_stage=11,
            question_type="mcq",
            difficulty="applied",
            dimension="transfer",
            prompt="Before applying this paper's insight to a real engineering system, what should you verify first?",
            options=[
                "Whether your real-world data, constraints, and failure costs match the paper's tested assumptions",
                "Whether the paper's PDF has two columns",
                "Whether the title uses the word 'novel'",
                "Whether you memorized every equation symbol",
            ],
            correct_option_index=0,
            rationale="Transferring research requires checking external validity and system trade-offs.",
            remediation_stage=11,
            source_refs=meth_refs,
        ),
        QuizQuestion(
            id="q_07",
            section_stage=7,
            question_type="short_answer",
            difficulty="conceptual",
            dimension="causal_explanation",
            prompt="In 1–3 sentences, explain what the authors actually did in their methodology and what they compared against.",
            expected_answer_rubric=(
                "Mentions the core experimental/methodological procedure, what variable or mechanism was tested, "
                "and how it was compared against a baseline or control."
            ),
            rationale="A strong answer connects the input setup, the tested mechanism/variable, and the comparison.",
            remediation_stage=7,
            source_refs=meth_refs,
        ),
        QuizQuestion(
            id="q_08",
            section_stage=10,
            question_type="short_answer",
            difficulty="applied",
            dimension="limitations",
            prompt="Name one important limitation or boundary condition of this paper's evidence.",
            expected_answer_rubric=(
                "Identifies a concrete scope limit, assumption, dataset/model constraint, or caveat from Stage 10."
            ),
            rationale="Recognizing what a paper does NOT establish prevents overclaiming.",
            remediation_stage=10,
            source_refs=lim_refs,
        ),
    ]
    return questions, ProviderMetadata(provider_name="mock", model_name="paperlens-mock-v1")
