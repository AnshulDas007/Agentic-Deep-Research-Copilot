"""
Document Loader — PDF parsing & text extraction using pypdf.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from pypdf import PdfReader


@dataclass
class PageContent:
    """One page of extracted text."""
    page_number: int
    text: str


def load_pdf(file_path: str) -> list[PageContent]:
    """
    Extract text from every page of a PDF.

    Args:
        file_path: Absolute or relative path to the PDF file.

    Returns:
        A list of PageContent objects, one per page.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If no text could be extracted.
    """
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"PDF not found: {file_path}")

    reader = PdfReader(file_path)
    pages: list[PageContent] = []

    for idx, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        text = text.strip()
        if text:
            pages.append(PageContent(page_number=idx, text=text))

    if not pages:
        raise ValueError(f"No extractable text found in {file_path}")

    return pages


def load_pdf_from_bytes(content: bytes, filename: str = "upload.pdf") -> list[PageContent]:
    """
    Extract text from raw PDF bytes (useful for in-memory uploads).
    Writes to a temporary file, parses, then cleans up.
    """
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        return load_pdf(tmp_path)
    finally:
        os.unlink(tmp_path)
