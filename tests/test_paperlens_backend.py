import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, Optional

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "packages" / "schemas" / "python"))

from ai.extract import PDFValidationError, PyMuPDFExtractor, validate_pdf_bytes
from infra.db.sample_paper import get_sample_paper_pdf_bytes
from paperlens_schemas.lesson import LessonDocument
from services.api.app.config import Settings
from services.api.app.db.database import Database
from services.api.app.main import create_app
from services.api.app.reaper import reap_expired_papers
from services.api.app.state import AppContainer, set_container
from services.api.app.storage.local import LocalStorage


class _Resp:
    def __init__(self, status_code: int, headers: Dict[str, str], body: bytes) -> None:
        self.status_code = status_code
        self.headers = headers
        self.content = body
        self.text = body.decode("utf-8", errors="replace")

    def json(self) -> Any:
        return json.loads(self.text)


class SimpleASGITestClient:
    def __init__(self, app) -> None:
        self.app = app

    def request(
        self,
        method: str,
        path: str,
        *,
        headers: Optional[Dict[str, str]] = None,
        json_body: Any = None,
        files: Optional[Dict[str, tuple[str, bytes, str]]] = None,
    ) -> _Resp:
        req_headers = {k.lower(): v for k, v in (headers or {}).items()}
        body = b""
        if json_body is not None:
            body = json.dumps(json_body).encode("utf-8")
            req_headers["content-type"] = "application/json"
        elif files is not None:
            boundary = "----PaperLensTestBoundary7MA4YWxkTrZu0gW"
            parts = []
            for field, (fname, fbytes, ctype) in files.items():
                parts.append(
                    f"--{boundary}\r\n"
                    f'Content-Disposition: form-data; name="{field}"; filename="{fname}"\r\n'
                    f"Content-Type: {ctype}\r\n\r\n".encode("utf-8")
                    + fbytes
                    + b"\r\n"
                )
            parts.append(f"--{boundary}--\r\n".encode("utf-8"))
            body = b"".join(parts)
            req_headers["content-type"] = f"multipart/form-data; boundary={boundary}"

        req_headers["content-length"] = str(len(body))
        raw_headers = [(k.encode("latin-1"), v.encode("latin-1")) for k, v in req_headers.items()]
        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": method.upper(),
            "scheme": "http",
            "path": path,
            "raw_path": path.encode("ascii"),
            "query_string": b"",
            "headers": raw_headers,
            "client": ("127.0.0.1", 50000),
            "server": ("testserver", 80),
        }

        sent_body = False
        status_code = 500
        resp_headers: Dict[str, str] = {}
        chunks: list[bytes] = []

        async def receive():
            nonlocal sent_body
            if not sent_body:
                sent_body = True
                return {"type": "http.request", "body": body, "more_body": False}
            return {"type": "http.disconnect"}

        async def send(message):
            nonlocal status_code, resp_headers
            if message["type"] == "http.response.start":
                status_code = message["status"]
                resp_headers = {
                    k.decode("latin-1").lower(): v.decode("latin-1")
                    for k, v in message.get("headers", [])
                }
            elif message["type"] == "http.response.body":
                chunks.append(message.get("body", b""))

        asyncio.run(self.app(scope, receive, send))
        return _Resp(status_code, resp_headers, b"".join(chunks))

    def get(self, path: str, headers=None) -> _Resp:
        return self.request("GET", path, headers=headers)

    def post(self, path: str, headers=None, json=None, files=None) -> _Resp:
        return self.request("POST", path, headers=headers, json_body=json, files=files)


class PaperLensBackendTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        tmp_path = Path(self.tmpdir.name)
        settings = Settings(
            db_path=str(tmp_path / "test.db"),
            local_storage_dir=str(tmp_path / "storage"),
            paper_ttl_minutes=60,
            max_pdf_size_mb=5,
            max_total_storage_mb=10,
            rate_limit_enabled=True,
            rate_limit_uploads_per_hour=5,
            rate_limit_tutor_per_hour=20,
            llm_provider="mock",
        )
        self.container = AppContainer(
            settings=settings,
            db=Database(settings.db_path),
            storage=LocalStorage(settings.local_storage_dir),
        )
        set_container(self.container)
        self.app = create_app()
        self.client = SimpleASGITestClient(self.app)
        self.headers_a = {"X-Session-ID": "sess_alpha_123456"}
        self.headers_b = {"X-Session-ID": "sess_beta_987654"}

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_pdf_validator_rejects_invalid_and_oversized(self) -> None:
        with self.assertRaises(PDFValidationError):
            validate_pdf_bytes(b"", "empty.pdf")
        with self.assertRaises(PDFValidationError):
            validate_pdf_bytes(b"NOT A PDF", "fake.pdf", content_type="application/pdf")
        with self.assertRaises(PDFValidationError):
            validate_pdf_bytes(b"%PDF-1.4 " + b"x" * (2 * 1024 * 1024), "big.pdf", max_size_mb=1)

    def test_extractor_and_verifier_grounding(self) -> None:
        pdf_bytes = get_sample_paper_pdf_bytes()
        val = validate_pdf_bytes(pdf_bytes, "sample.pdf")
        parsed = PyMuPDFExtractor().extract(
            pdf_bytes,
            paper_id="paper_test",
            filename="sample.pdf",
            sha256=val.sha256,
        )
        self.assertGreaterEqual(len(parsed.pages), 3)
        self.assertGreater(len(parsed.blocks), 10)
        self.assertIn("Positional Recall", parsed.quality.detected_title or "")

    def test_full_end_to_end_learning_flow_and_session_isolation(self) -> None:
        # 1. Empty dashboard
        summary = self.client.get("/api/v1/dashboard/summary", headers=self.headers_a)
        self.assertEqual(summary.status_code, 200)
        self.assertEqual(summary.json()["papers_uploaded"], 0)
        self.assertIsNone(summary.json()["quiz_mastery"])

        # 2. Load sample paper
        res = self.client.post("/api/v1/papers/sample", headers=self.headers_a)
        self.assertEqual(res.status_code, 200)
        paper_id = res.json()["paper_id"]

        # 3. Session B cannot access Session A's paper
        res_b = self.client.get(f"/api/v1/papers/{paper_id}", headers=self.headers_b)
        self.assertEqual(res_b.status_code, 404)

        # 4. Fetch 12-stage lesson & verify all 12 stages
        lesson_res = self.client.get(f"/api/v1/papers/{paper_id}/lesson", headers=self.headers_a)
        self.assertEqual(lesson_res.status_code, 200)
        lesson = LessonDocument.model_validate(lesson_res.json())
        self.assertEqual(len(lesson.sections), 12)
        self.assertTrue(lesson.validation_report.passed)
        self.assertGreater(len(lesson.prerequisites.essential), 0)

        # 5. Fetch PDF stream
        pdf_res = self.client.get(f"/api/v1/papers/{paper_id}/pdf", headers=self.headers_a)
        self.assertEqual(pdf_res.status_code, 200)
        self.assertEqual(pdf_res.headers["content-type"], "application/pdf")

        # 6. Targeted explanation
        exp_res = self.client.post(
            f"/api/v1/papers/{paper_id}/sections/section_07/explain",
            json={"mode": "simpler_analogy"},
            headers=self.headers_a,
        )
        self.assertEqual(exp_res.status_code, 200)
        self.assertIn("analogy", exp_res.json()["explanation"].lower())

        # 7. Grounded AI Tutor
        tutor_res = self.client.post(
            f"/api/v1/papers/{paper_id}/tutor",
            json={"question": "What happened at position 10?", "section_stage": 9},
            headers=self.headers_a,
        )
        self.assertEqual(tutor_res.status_code, 200)
        self.assertGreater(len(tutor_res.json()["citations"]), 0)

        # 8. Quiz & Teach-back
        quiz_res = self.client.get(f"/api/v1/papers/{paper_id}/quiz", headers=self.headers_a)
        self.assertEqual(quiz_res.status_code, 200)
        q1 = quiz_res.json()["questions"][0]
        att_res = self.client.post(
            f"/api/v1/papers/{paper_id}/quiz/attempts",
            json={"question_id": q1["id"], "selected_option_index": q1["correct_option_index"]},
            headers=self.headers_a,
        )
        self.assertEqual(att_res.status_code, 200)
        self.assertTrue(att_res.json()["rubric"]["is_correct"])

        tb_res = self.client.post(
            f"/api/v1/papers/{paper_id}/quiz/teach-back",
            json={
                "why_written": "Engineers stuff many documents into prompts without knowing middle items fail.",
                "what_new": "A controlled diagnostic isolating document position across 20 passages.",
                "how_it_works": "They moved the gold answer across positions 1 to 20 holding length fixed.",
                "what_evidence_shows": "Accuracy drops from 76% at the start to 46% in the middle.",
            },
            headers=self.headers_a,
        )
        self.assertEqual(tb_res.status_code, 200)
        self.assertEqual(tb_res.json()["rubric"]["score"], 1.0)

        # 9. Notes & Study Pack Export
        note_res = self.client.post(
            f"/api/v1/papers/{paper_id}/notes",
            json={"section_stage": 9, "page_number": 2, "content": "Remember U-shaped curve!"},
            headers=self.headers_a,
        )
        self.assertEqual(note_res.status_code, 201 if note_res.status_code == 201 else 200)

        export_res = self.client.get(f"/api/v1/papers/{paper_id}/export", headers=self.headers_a)
        self.assertEqual(export_res.status_code, 200)
        self.assertIn("PaperLens Study Pack", export_res.text)
        self.assertIn("Remember U-shaped curve!", export_res.text)

        # 10. Clear session deletes paper & stored PDF
        clr_res = self.client.post("/api/v1/session/clear", headers=self.headers_a)
        self.assertEqual(clr_res.status_code, 200)
        self.assertEqual(clr_res.json()["cleared"], 1)
        self.assertEqual(self.container.storage.total_bytes(), 0)

    def test_upload_and_ttl_reaper(self) -> None:
        pdf_bytes = get_sample_paper_pdf_bytes()
        up = self.client.post(
            "/api/v1/papers",
            files={"file": ("uploaded_study.pdf", pdf_bytes, "application/pdf")},
            headers=self.headers_a,
        )
        self.assertEqual(up.status_code, 200)
        paper_id = up.json()["paper_id"]

        # Force expires_at into the past and run reaper
        import asyncio

        asyncio.run(
            self.container.db.execute(
                "UPDATE papers SET expires_at = '2020-01-01T00:00:00+00:00' WHERE id = ?",
                (paper_id,),
            )
        )
        deleted_count = asyncio.run(
            reap_expired_papers(self.container.db, self.container.storage)
        )
        self.assertEqual(deleted_count, 1)
        self.assertEqual(self.container.storage.total_bytes(), 0)


if __name__ == "__main__":
    unittest.main()
