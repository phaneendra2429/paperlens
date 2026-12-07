from paperlens_schemas.common import ReadingLevel
from services.api.app.jobs.pipeline import run_paper_pipeline
from services.api.app.state import get_container


async def process_paper_job(ctx, paper_id: str, job_id: str, reading_level: str = "complete_beginner"):
    container = get_container()
    await run_paper_pipeline(container, paper_id, job_id, ReadingLevel(reading_level))


class WorkerSettings:
    functions = [process_paper_job]
