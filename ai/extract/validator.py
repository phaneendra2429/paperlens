import hashlib
from dataclasses import dataclass
from typing import Optional


class PDFValidationError(ValueError):
    """User-facing validation error for invalid, oversized, or encrypted PDFs."""


@dataclass
class ValidatedPDF:
    sha256: str
    size_bytes: int
    filename: str


def validate_pdf_bytes(
    data: bytes,
    filename: str,
    content_type: Optional[str] = None,
    max_size_mb: int = 20,
) -> ValidatedPDF:
    if not data:
        raise PDFValidationError("Cannot open PDF; the uploaded file is empty.")

    size_bytes = len(data)
    max_bytes = max_size_mb * 1024 * 1024
    if size_bytes > max_bytes:
        raise PDFValidationError(
            f"PDF exceeds the {max_size_mb} MB limit ({size_bytes / (1024 * 1024):.1f} MB). "
            "Please upload a smaller file."
        )

    # Check PDF magic bytes (%PDF-) within first 1024 bytes
    header = data[:1024]
    if b"%PDF-" not in header:
        raise PDFValidationError("Cannot open PDF; upload another copy.")

    if content_type and content_type not in {
        "application/pdf",
        "application/x-pdf",
        "application/octet-stream",
    }:
        raise PDFValidationError(
            f"Unsupported file type '{content_type}'. Please upload a PDF document."
        )

    # Quick check for PDF encryption dictionary
    if b"/Encrypt" in data and b"%%EOF" in data[-4096:]:
        # Verify with PyMuPDF if available
        try:
            import fitz  # type: ignore

            doc = fitz.open(stream=data, filetype="pdf")
            if doc.is_encrypted:
                raise PDFValidationError(
                    "This PDF is password-protected or encrypted. Please upload an unlocked copy."
                )
        except ImportError:
            raise PDFValidationError(
                "This PDF appears to be encrypted. Please upload an unlocked copy."
            )

    sha256 = hashlib.sha256(data).hexdigest()
    return ValidatedPDF(sha256=sha256, size_bytes=size_bytes, filename=filename)
