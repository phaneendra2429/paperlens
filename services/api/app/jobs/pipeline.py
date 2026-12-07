import json
from typing import Optional

from ai.analyze.analyzer import analyze_paper
from ai.assess.quiz_generator import generate_quiz_bank
from ai.curriculum.planner import build_learning_plan
from ai.explain.section_generator import generate_all_sections
from ai.extract import get_pdf_extractor
from ai.verify.verifier import verify_lesson
from paperlens_schemas.common import JobStatus, ReadingLevel
from services.api.app.reaper import utc_now_iso
from services.api.app.state import AppContainer


async def _update_job(
    container: AppContainer,
    job_id: str,
    paper_id: str,
    status: JobStatus,
    progress_pct: int,
    error_message: Optional[str] = None,
    finished: bool = False,
) -> None:
    finished_at = utc_now_iso() if finished else None
    await container.db.execute(
        """
        UPDATE generation_jobs
        SET status = ?, current_stage = ?, progress_pct = ?, error_message = ?, finished_at = COALESCE(?, finished_at)
        WHERE id = ?
        """,
        (status.value, status.value, progress_pct, error_message, finished_at, job_id),
    )
    await container.db.execute(
        "UPDATE papers SET ingest_status = ? WHERE id = ?",
        (status.value, paper_id),
    )


async def run_paper_pipeline(
    container: AppContainer,
    paper_id: str,
    job_id: str,
    reading_level: ReadingLevel = ReadingLevel.COMPLETE_BEGINNER,
) -> None:
    try:
        paper_row = await container.db.fetch_one(
            "SELECT * FROM papers WHERE id = ?", (paper_id,)
        )
        if not paper_row:
            return

        provider = container.get_provider()

        # 1. Extracting
        await _update_job(container, job_id, paper_id, JobStatus.EXTRACTING, 15)
        pdf_bytes = container.storage.read_bytes(paper_row["object_key"])
        extractor = get_pdf_extractor(container.settings.extractor_backend)
        parsed = extractor.extract(
            pdf_bytes,
            paper_id=paper_id,
            filename=paper_row["filename"],
            sha256=paper_row["sha256"],
            max_pages=container.settings.max_pdf_pages,
        )

        title = parsed.quality.detected_title or paper_row["title"] or paper_row["filename"]
        await container.db.execute(
            """
            UPDATE papers
            SET title = ?, authors_json = ?, year = ?, abstract = ?,
                page_count = ?, parse_quality = ?, quality_report_json = ?
            WHERE id = ?
            """,
            (
                title,
                json.dumps(parsed.quality.detected_authors),
                parsed.quality.detected_year,
                parsed.quality.detected_abstract,
                parsed.quality.total_pages,
                parsed.quality.overall_quality,
                parsed.quality.model_dump_json(),
                paper_id,
            ),
        )
        await container.db.execute(
            """
            INSERT INTO parsed_papers (paper_id, parsed_json)
            VALUES (?, ?)
            ON CONFLICT(paper_id) DO UPDATE SET parsed_json = excluded.parsed_json
            """,
            (paper_id, parsed.model_dump_json()),
        )

        # 2. Analyzing
        await _update_job(container, job_id, paper_id, JobStatus.ANALYZING, 35)
        analysis, _ = await analyze_paper(parsed, provider)
        cats_json = json.dumps(
            [
                {
                    "category": c.category.value,
                    "confidence": c.confidence,
                    "rationale": c.rationale,
                }
                for c in analysis.categories
            ]
        )
        await container.db.execute(
            """
            UPDATE papers SET categories_json = ?, difficulty_estimate = ?
            WHERE id = ?
            """,
            (cats_json, analysis.difficulty_estimate, paper_id),
        )
        await container.db.execute(
            """
            INSERT INTO paper_analyses (paper_id, analysis_json)
            VALUES (?, ?)
            ON CONFLICT(paper_id) DO UPDATE SET analysis_json = excluded.analysis_json
            """,
            (paper_id, analysis.model_dump_json()),
        )

        # 3. Planning
        await _update_job(container, job_id, paper_id, JobStatus.PLANNING, 55)
        plan, _ = await build_learning_plan(parsed, analysis, provider)

        # 4. Generating 12-stage lesson + quiz bank
        await _update_job(container, job_id, paper_id, JobStatus.GENERATING, 75)
        lesson, _ = await generate_all_sections(
            parsed, analysis, plan, reading_level, provider
        )
        questions, _ = await generate_quiz_bank(lesson, analysis, provider)

        # 5. Verifying
        await _update_job(container, job_id, paper_id, JobStatus.VERIFYING, 90)
        verified_lesson = verify_lesson(lesson, parsed)

        await container.db.execute(
            """
            INSERT INTO lessons (paper_id, schema_version, lesson_json, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(paper_id) DO UPDATE SET lesson_json = excluded.lesson_json, created_at = excluded.created_at
            """,
            (
                paper_id,
                verified_lesson.schema_version,
                verified_lesson.model_dump_json(),
                utc_now_iso(),
            ),
        )
        await container.db.execute(
            """
            INSERT INTO quizzes (paper_id, questions_json)
            VALUES (?, ?)
            ON CONFLICT(paper_id) DO UPDATE SET questions_json = excluded.questions_json
            """,
            (paper_id, json.dumps([q.model_dump() for q in questions])),
        )

        final_status = (
            JobStatus.NEEDS_REVIEW
            if parsed.quality.overall_quality in {"low_text_scanned", "failed"}
            else JobStatus.READY
        )
        await _update_job(container, job_id, paper_id, final_status, 100, finished=True)

    except Exception as exc:
        await _update_job(
            container,
            job_id,
            paper_id,
            JobStatus.FAILED,
            0,
            error_message=str(exc),
            finished=True,
        )
