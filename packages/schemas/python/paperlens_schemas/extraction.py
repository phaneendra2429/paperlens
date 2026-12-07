from typing import List, Optional
from pydantic import BaseModel, Field

from .common import BoundingBox


class PaperPageInfo(BaseModel):
    page_number: int = Field(ge=1)
    width: float
    height: float
    char_count: int = 0
    is_low_text: bool = False


class SourceBlock(BaseModel):
    id: str
    page_number: int = Field(ge=1)
    section_hint: Optional[str] = None
    text: str
    block_type: str = "paragraph"  # paragraph | heading | list | table | equation | caption
    bounding_box: Optional[BoundingBox] = None
    extraction_confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class ExtractionQualityReport(BaseModel):
    overall_quality: str = "good"  # good | partial | low_text_scanned | failed
    total_pages: int = 0
    empty_pages: List[int] = Field(default_factory=list)
    low_text_pages: List[int] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    detected_title: Optional[str] = None
    detected_authors: List[str] = Field(default_factory=list)
    detected_abstract: Optional[str] = None
    detected_year: Optional[str] = None
    language: str = "en"


class ParsedPaper(BaseModel):
    paper_id: str
    filename: str
    sha256: str
    pages: List[PaperPageInfo] = Field(default_factory=list)
    blocks: List[SourceBlock] = Field(default_factory=list)
    quality: ExtractionQualityReport = Field(default_factory=ExtractionQualityReport)
