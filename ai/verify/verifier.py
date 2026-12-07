import re
from typing import Dict, Set

from paperlens_schemas.extraction import ParsedPaper, SourceBlock
from paperlens_schemas.lesson import LessonDocument, ValidationReport


def verify_lesson(lesson: LessonDocument, parsed: ParsedPaper) -> LessonDocument:
    """
    Grounds and validates generated lesson against extracted ParsedPaper:
    1. Verifies every SourceRef points to a real page and matching SourceBlock.
    2. Checks headline numeric tokens against extracted paper text.
    3. Ensures all 12 stages are present or explicitly marked non-applicable.
    """
    blocks_by_id: Dict[str, SourceBlock] = {b.id: b for b in parsed.blocks}
    valid_pages: Set[int] = {p.page_number for p in parsed.pages}
    full_text = " ".join(b.text for b in parsed.blocks)
    paper_numbers = set(re.findall(r"\b\d+(?:\.\d+)?%?\b", full_text))

    verified_citations = 0
    unverified_citations = 0
    numeric_warnings: list[str] = []
    stage_warnings: list[str] = []

    present_stages = {s.stage for s in lesson.sections}
    missing = sorted(set(range(1, 13)) - present_stages)
    if missing:
        stage_warnings.append(f"Missing expected stages: {missing}")

    for sec in lesson.sections:
        valid_refs = []
        for ref in sec.source_refs:
            page_ok = ref.page_number in valid_pages
            blk = blocks_by_id.get(ref.block_id)
            if page_ok and blk is not None:
                verified_citations += 1
                if ref.bounding_box is None and blk.bounding_box is not None:
                    ref.bounding_box = blk.bounding_box
                valid_refs.append(ref)
            else:
                unverified_citations += 1
                ref.is_approximate = True
                if page_ok:
                    valid_refs.append(ref)

        sec.source_refs = valid_refs

        # Check numeric tokens in beginner/conceptual claims for Stage 9 (Experiments & Evidence)
        if sec.stage == 9 and parsed.blocks:
            sec_nums = set(re.findall(r"\b\d{2,}(?:\.\d+)?%\b", sec.conceptual_explanation))
            unmatched = [n for n in sec_nums if n not in paper_numbers]
            if unmatched:
                warn = f"Stage 9 contains percentage(s) not verbatim in extracted text: {unmatched}"
                numeric_warnings.append(warn)
                if warn not in sec.uncertainty_notes:
                    sec.uncertainty_notes.append(warn)

    if unverified_citations > 0:
        stage_warnings.append(
            f"{unverified_citations} citation reference(s) could not be matched to exact blocks."
        )

    lesson.validation_report = ValidationReport(
        passed=(len(missing) == 0 and unverified_citations == 0),
        verified_citations=verified_citations,
        unverified_citations=unverified_citations,
        numeric_warnings=numeric_warnings,
        stage_warnings=stage_warnings,
    )
    return lesson
