from .docling_extractor import DoclingExtractor
from .pymupdf_extractor import PDFExtractor, PyMuPDFExtractor
from .validator import PDFValidationError, ValidatedPDF, validate_pdf_bytes


def get_pdf_extractor(backend: str = "pymupdf") -> PDFExtractor:
    if (backend or "pymupdf").lower().strip() == "docling":
        return DoclingExtractor()
    return PyMuPDFExtractor()


__all__ = [
    "DoclingExtractor",
    "PDFExtractor",
    "PDFValidationError",
    "PyMuPDFExtractor",
    "ValidatedPDF",
    "get_pdf_extractor",
    "validate_pdf_bytes",
]
