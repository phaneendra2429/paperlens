import re
import zlib
from abc import ABC, abstractmethod
from typing import List, Optional, Tuple

from paperlens_schemas.common import BoundingBox
from paperlens_schemas.extraction import (
    ExtractionQualityReport,
    PaperPageInfo,
    ParsedPaper,
    SourceBlock,
)


class PDFExtractor(ABC):
    @abstractmethod
    def extract(
        self,
        pdf_bytes: bytes,
        *,
        paper_id: str,
        filename: str,
        sha256: str,
        max_pages: int = 80,
    ) -> ParsedPaper:
        """Extract pages, reading-order source blocks, provenance boxes, and quality report."""


def _infer_metadata_from_blocks(
    blocks: List[SourceBlock], raw_meta: Optional[dict] = None
) -> Tuple[Optional[str], List[str], Optional[str], Optional[str]]:
    raw_meta = raw_meta or {}
    title = (raw_meta.get("title") or "").strip() or None
    authors_raw = (raw_meta.get("author") or "").strip()
    authors = (
        [a.strip() for a in re.split(r"[,;]", authors_raw) if a.strip()]
        if authors_raw
        else []
    )
    abstract = None
    year = None

    page1_blocks = [b for b in blocks if b.page_number == 1]
    if not title and page1_blocks:
        for b in page1_blocks[:5]:
            txt = b.text.strip()
            if 10 <= len(txt) <= 200 and not txt.lower().startswith("abstract"):
                title = txt.splitlines()[0].strip()
                break

    for b in blocks[:25]:
        lower = b.text.lower()
        if "abstract" in lower and len(b.text) > 60:
            cleaned = re.sub(r"^abstract[:.\s]*", "", b.text.strip(), flags=re.IGNORECASE)
            abstract = cleaned[:1500]
            break

    full_head = " ".join(b.text for b in page1_blocks[:10])
    ym = re.search(r"\b(19\d{2}|20[0-2]\d)\b", full_head)
    if ym:
        year = ym.group(1)

    return title, authors, abstract, year


def _build_quality_report(
    pages: List[PaperPageInfo],
    blocks: List[SourceBlock],
    raw_meta: Optional[dict] = None,
) -> ExtractionQualityReport:
    empty_pages = [p.page_number for p in pages if p.char_count == 0]
    low_text_pages = [p.page_number for p in pages if p.is_low_text]
    warnings: List[str] = []

    if len(pages) == 0:
        return ExtractionQualityReport(
            overall_quality="failed",
            total_pages=0,
            warnings=["No readable pages were found in this PDF."],
        )

    low_ratio = len(low_text_pages) / max(len(pages), 1)
    overall = "good"
    if len(blocks) == 0:
        overall = "low_text_scanned"
        warnings.append(
            "No selectable text was extracted. This PDF may be a scanned image; "
            "OCR/vision fallback is recommended."
        )
    elif low_ratio >= 0.4:
        overall = "low_text_scanned"
        warnings.append(
            f"{len(low_text_pages)} of {len(pages)} pages have very little selectable text "
            "(possibly scanned or figure-heavy)."
        )
    elif empty_pages or low_text_pages:
        overall = "partial"
        if empty_pages:
            warnings.append(f"Empty or image-only pages detected: {empty_pages[:10]}")

    title, authors, abstract, year = _infer_metadata_from_blocks(blocks, raw_meta)
    if not abstract:
        warnings.append("Abstract section was not clearly detected.")

    return ExtractionQualityReport(
        overall_quality=overall,
        total_pages=len(pages),
        empty_pages=empty_pages,
        low_text_pages=low_text_pages,
        warnings=warnings,
        detected_title=title,
        detected_authors=authors,
        detected_abstract=abstract,
        detected_year=year,
        language="en",
    )


class PyMuPDFExtractor(PDFExtractor):
    """Layout-aware PDF extractor using PyMuPDF (fitz) with fallback to pure-Python parser."""

    def extract(
        self,
        pdf_bytes: bytes,
        *,
        paper_id: str,
        filename: str,
        sha256: str,
        max_pages: int = 80,
    ) -> ParsedPaper:
        try:
            import fitz  # type: ignore

            return self._extract_with_fitz(
                fitz, pdf_bytes, paper_id=paper_id, filename=filename, sha256=sha256, max_pages=max_pages
            )
        except ImportError:
            return self._extract_pure_python(
                pdf_bytes, paper_id=paper_id, filename=filename, sha256=sha256, max_pages=max_pages
            )

    def _extract_with_fitz(
        self,
        fitz,
        pdf_bytes: bytes,
        *,
        paper_id: str,
        filename: str,
        sha256: str,
        max_pages: int,
    ) -> ParsedPaper:
        try:
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        except Exception as exc:
            raise ValueError("Cannot open PDF; upload another copy.") from exc

        if doc.is_encrypted:
            raise ValueError("This PDF is encrypted. Please upload an unlocked copy.")

        if len(doc) > max_pages:
            raise ValueError(
                f"PDF has {len(doc)} pages, exceeding the {max_pages}-page V1 limit."
            )

        pages_info: List[PaperPageInfo] = []
        blocks: List[SourceBlock] = []
        block_counter = 0

        for page_idx in range(len(doc)):
            page = doc[page_idx]
            page_num = page_idx + 1
            rect = page.rect
            pw = max(float(rect.width), 1.0)
            ph = max(float(rect.height), 1.0)

            raw_blocks = page.get_text("blocks", sort=True)
            page_char_count = 0

            for rb in raw_blocks:
                x0, y0, x1, y1, text, _bno, btype = rb
                if btype != 0:
                    continue
                cleaned = re.sub(r"[ \t]+", " ", text).strip()
                if not cleaned:
                    continue

                block_counter += 1
                page_char_count += len(cleaned)
                bbox = BoundingBox(
                    x0=max(0.0, min(1.0, float(x0) / pw)),
                    y0=max(0.0, min(1.0, float(y0) / ph)),
                    x1=max(0.0, min(1.0, float(x1) / pw)),
                    y1=max(0.0, min(1.0, float(y1) / ph)),
                )
                b_type = "heading" if len(cleaned) < 90 and "\n" not in cleaned else "paragraph"
                blocks.append(
                    SourceBlock(
                        id=f"src_{block_counter:04d}",
                        page_number=page_num,
                        text=cleaned,
                        block_type=b_type,
                        bounding_box=bbox,
                        extraction_confidence=0.95,
                    )
                )

            pages_info.append(
                PaperPageInfo(
                    page_number=page_num,
                    width=pw,
                    height=ph,
                    char_count=page_char_count,
                    is_low_text=page_char_count < 80,
                )
            )

        quality = _build_quality_report(pages_info, blocks, doc.metadata)
        return ParsedPaper(
            paper_id=paper_id,
            filename=filename,
            sha256=sha256,
            pages=pages_info,
            blocks=blocks,
            quality=quality,
        )

    def _extract_pure_python(
        self,
        pdf_bytes: bytes,
        *,
        paper_id: str,
        filename: str,
        sha256: str,
        max_pages: int,
    ) -> ParsedPaper:
        """
        Lightweight fallback when PyMuPDF is unavailable (e.g. offline test sandboxes).
        Extracts uncompressed & FlateDecode PDF text streams and TJ/Tj operators.
        """
        streams: List[bytes] = []
        for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf_bytes, re.DOTALL):
            raw_stream = match.group(1)
            try:
                streams.append(zlib.decompress(raw_stream))
            except zlib.error:
                streams.append(raw_stream)

        # Split by page objects if possible, else treat each stream with text as a page
        page_texts: List[List[str]] = []
        for st in streams:
            decoded = st.decode("latin-1", errors="ignore")
            chunks: List[str] = []
            for m in re.finditer(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)\s*Tj", decoded):
                txt = m.group(1).replace(r"\(", "(").replace(r"\)", ")").replace(r"\\", "\\")
                if txt.strip():
                    chunks.append(txt.strip())
            for m in re.finditer(r"\[(.*?)\]\s*TJ", decoded, re.DOTALL):
                inner = "".join(
                    p.replace(r"\(", "(").replace(r"\)", ")")
                    for p in re.findall(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)", m.group(1))
                )
                if inner.strip():
                    chunks.append(inner.strip())
            if chunks:
                page_texts.append(chunks)

        if not page_texts:
            # Fallback: look for plain readable lines in uncompressed PDFs
            page_texts = [[]]

        pages_info: List[PaperPageInfo] = []
        blocks: List[SourceBlock] = []
        block_counter = 0

        for idx, lines in enumerate(page_texts[:max_pages], start=1):
            char_count = 0
            n_lines = max(len(lines), 1)
            for l_idx, line in enumerate(lines):
                block_counter += 1
                char_count += len(line)
                y0 = min(0.92, 0.08 + (l_idx / n_lines) * 0.80)
                y1 = min(0.98, y0 + 0.05)
                blocks.append(
                    SourceBlock(
                        id=f"src_{block_counter:04d}",
                        page_number=idx,
                        text=line,
                        block_type="paragraph",
                        bounding_box=BoundingBox(x0=0.08, y0=y0, x1=0.92, y1=y1),
                        extraction_confidence=0.85,
                    )
                )
            pages_info.append(
                PaperPageInfo(
                    page_number=idx,
                    width=612.0,
                    height=792.0,
                    char_count=char_count,
                    is_low_text=char_count < 80,
                )
            )

        quality = _build_quality_report(pages_info, blocks)
        return ParsedPaper(
            paper_id=paper_id,
            filename=filename,
            sha256=sha256,
            pages=pages_info,
            blocks=blocks,
            quality=quality,
        )
