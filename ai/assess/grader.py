import re
from typing import List

from ai.providers.base import LLMProvider, ProviderMetadata
from paperlens_schemas.assessment import (
    QuizQuestion,
    RubricScore,
    TeachBackRequest,
)


async def grade_quiz_answer(
    question: QuizQuestion,
    selected_option_index: int | None,
    text_answer: str | None,
    provider: LLMProvider,
) -> tuple[RubricScore, ProviderMetadata]:
    if question.question_type == "mcq":
        is_correct = selected_option_index == question.correct_option_index
        meta = ProviderMetadata(provider_name="deterministic", model_name="mcq-exact")
        if is_correct:
            return (
                RubricScore(
                    score=1.0,
                    is_correct=True,
                    strengths=["Selected the evidence-supported option."],
                    gaps=[],
                    feedback=f"Correct! {question.rationale}",
                ),
                meta,
            )
        return (
            RubricScore(
                score=0.0,
                is_correct=False,
                strengths=[],
                gaps=[question.misconception_note or "Review the cited section for details."],
                feedback=f"Not quite. {question.rationale}",
            ),
            meta,
        )

    # Short answer grading
    answer = (text_answer or "").strip()
    if not answer:
        return (
            RubricScore(
                score=0.0,
                is_correct=False,
                strengths=[],
                gaps=["No answer was provided."],
                feedback="Write 1–3 sentences in your own words to get rubric feedback.",
            ),
            ProviderMetadata(provider_name="deterministic", model_name="rubric-v1"),
        )

    if provider.name != "mock":
        messages = [
            {
                "role": "system",
                "content": (
                    "Grade the learner's short answer fairly against the rubric. "
                    "Provide specific strengths, gaps, and constructive feedback. "
                    "Do not overstate grading certainty."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Question: {question.prompt}\n"
                    f"Rubric: {question.expected_answer_rubric}\n"
                    f"Reference rationale: {question.rationale}\n"
                    f"Learner answer: {answer}"
                ),
            },
        ]
        return await provider.generate_structured(
            messages, RubricScore, stage="validate_claims"
        )

    # Deterministic keyword-overlap + length rubric for mock mode
    rubric_tokens = set(re.findall(r"[a-z]{4,}", question.expected_answer_rubric.lower()))
    ans_tokens = set(re.findall(r"[a-z]{4,}", answer.lower()))
    overlap = len(rubric_tokens & ans_tokens)
    word_count = len(answer.split())

    score = 0.35 if word_count >= 6 else 0.15
    if overlap >= 3:
        score = 0.9
    elif overlap >= 1:
        score = 0.7

    is_correct = score >= 0.65
    strengths = ["Clear attempt in your own words."]
    if overlap >= 1:
        strengths.append("Connected your explanation to key concepts in the paper.")
    gaps: List[str] = []
    if overlap < 2:
        gaps.append(f"Consider mentioning: {question.expected_answer_rubric}")

    return (
        RubricScore(
            score=round(score, 2),
            is_correct=is_correct,
            strengths=strengths,
            gaps=gaps,
            feedback=(
                f"{'Strong explanation!' if is_correct else 'Good start — refine slightly:'} "
                f"{question.rationale}"
            ),
        ),
        ProviderMetadata(provider_name="mock", model_name="paperlens-mock-v1"),
    )


async def grade_teach_back(
    paper_title: str,
    payload: TeachBackRequest,
    provider: LLMProvider,
) -> tuple[RubricScore, ProviderMetadata]:
    parts = {
        "Why it was written": payload.why_written.strip(),
        "What is new": payload.what_new.strip(),
        "How it works": payload.how_it_works.strip(),
        "What the evidence shows": payload.what_evidence_shows.strip(),
    }

    if provider.name != "mock":
        messages = [
            {
                "role": "system",
                "content": (
                    "Evaluate the learner's 4-part teach-back of a research paper. "
                    "Reward clarity, accurate causal flow, and explicit recognition of evidence/limits."
                ),
            },
            {
                "role": "user",
                "content": f"Paper: {paper_title}\nTeach-back:\n{parts}",
            },
        ]
        return await provider.generate_structured(
            messages, RubricScore, stage="validate_claims"
        )

    strengths: List[str] = []
    gaps: List[str] = []
    filled = 0
    for label, text in parts.items():
        if len(text.split()) >= 5:
            filled += 1
            strengths.append(f"{label}: clearly articulated.")
        else:
            gaps.append(f"{label}: add a bit more detail (at least one full sentence).")

    score = round(filled / 4.0, 2)
    return (
        RubricScore(
            score=score,
            is_correct=score >= 0.75,
            strengths=strengths,
            gaps=gaps,
            feedback=(
                "Great teach-back! You covered the full research story in your own words."
                if score >= 0.75
                else "Solid progress—flesh out the remaining sections above so your summary tells the complete story."
            ),
        ),
        ProviderMetadata(provider_name="mock", model_name="paperlens-mock-v1"),
    )
