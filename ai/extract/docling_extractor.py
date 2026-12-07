import tempfile
from pathlib import Path

from paperlens_schemas.extraction import (
    ExtractionQualityReport,
    PaperPageInfo,
    ParsedPaper,
    SourceBlock,
)

from .pymupdf_extractor import PDFExtractor, PyMuPDFExtractor


class DoclingExtractor(PDFExtractor):
    """
    Optional layout-aware extractor using Docling (https://docling.ai/).
    Falls back to PyMuPDFExtractor if docling is not installed in the environment.
    """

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
            from docling.document_converter import DocumentConverter  # type: ignore
        except ImportError:
            return PyMuPDFExtractor().extract(
                pdf_bytes,
                paper_id=paper_id,
                filename=filename,
                sha256=sha256,
                max_pages=max_pages,
            )

        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=True) as tmp:
            Path(tmp.name).write_bytes(pdf_bytes)
            converter = DocumentConverter()
            result = converter.convert(tmp.name)
            doc = result.document
            md_text = doc.export_to_markdown()

        blocks = []
        for idx, para in enumerate(md_text.split("\n\n"), start=1):
            cleaned = para.strip()
            if not cleaned:
                continue
            blocks.append(
                SourceBlock(
                    id=f"src_{idx:04d}",
                    page_number=1,
                    text=cleaned,
                    block_type="heading" if cleaned.startswith("#") else "paragraph",
                    extraction_confidence=0.95,
                )
            )

        pages = [PaperPageInfo(page_number=1, width=612.0, height=792.0, char_count=len(md_text))]
        return ParsedPaper(
            paper_id=paper_id,
            filename=filename,
            sha256=sha256,
            pages=pages,
            blocks=blocks,
            quality=ExtractionQualityReport(overall_quality="good", total_pages=1),
        )
