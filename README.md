# PaperLens

**PaperLens** is a source-grounded AI research-paper learning platform. Upload any readable research paper PDF and learn it step-by-step through a 12-stage beginner-first teaching pathway synced with the original PDF, interactive diagrams, KaTeX equations, quizzes, a grounded AI tutor, and a downloadable Study Pack.

## Architecture
- **Frontend (`apps/web`)**: Next.js 15 + TypeScript + Tailwind CSS + PDF.js + KaTeX
- **Backend (`services/api`)**: FastAPI + SQLite (WAL mode) + anonymous ephemeral `session_id` isolation + automatic TTL reaper + sliding-window rate limiting
- **AI Pipeline (`ai/`)**: PDF validation & layout extraction (`PyMuPDF` / optional `Docling`), evidence-first analysis & 10-category classifier, adaptive curriculum planner, 12-stage section generator, citation/numerics verifier, quiz/teach-back grader, and retrieval-grounded tutor
- **Shared Schemas (`packages/schemas`)**: Versioned (`1.0`) Python Pydantic & TypeScript contracts

## Local Development

### 1. Backend API
```bash
cp .env.example .env
# Optional: set OPENAI_API_KEY in .env (without it, PaperLens runs in keyless Mock mode)
uv venv .venv && source .venv/bin/activate
uv pip install -e ".[dev]"
PYTHONPATH=.:packages/schemas/python uvicorn services.api.app.main:app --reload --port 8000
```

### 2. Frontend Web
```bash
pnpm --dir apps/web install
pnpm --dir apps/web dev
```
Open `http://localhost:3000`.

### 3. Run Tests
```bash
python3 -m unittest tests/test_paperlens_backend.py -v
```

## Single-VPS Deployment (Docker Compose)
1. Create `.env` on your VPS (or write it from GitHub Secrets during GitHub Actions deploy):
   - `OPENAI_API_KEY=sk-...`
   - `PAPER_TTL_MINUTES=120`
   - `MAX_TOTAL_STORAGE_MB=2048`
   - `RATE_LIMIT_UPLOADS_PER_HOUR=5`
   - `RATE_LIMIT_TUTOR_PER_HOUR=40`
2. Start the stack:
   ```bash
   docker compose up --build -d
   ```
SQLite runs in **WAL mode** inside the `paperlens_data` volume, and the background TTL reaper automatically deletes expired PDFs and cascading rows so your VPS disk stays clean.
