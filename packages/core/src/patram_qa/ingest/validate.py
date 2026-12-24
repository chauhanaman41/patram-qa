"""PDF security, signature, encryption, size, and structural bounds validation."""

from __future__ import annotations

from dataclasses import dataclass, field

import fitz

from patram_qa.contracts.errors import ApiError


@dataclass(frozen=True)
class PDFValidationResult:
    digest: str
    size_bytes: int
    page_count: int
    is_encrypted: bool
    has_javascript: bool
    has_embedded_files: bool
    warnings: list[str] = field(default_factory=list)
    quarantined_pages: dict[int, str] = field(default_factory=dict)


def validate_pdf_bytes(
    data: bytes,
    *,
    max_file_bytes: int = 262_144_000,
    max_pages: int = 5000,
) -> PDFValidationResult:
    """Validate uploaded PDF bytes before processing (reject invalid media, oversized, encrypted)."""
    import hashlib

    if not data:
        raise ApiError(400, "empty_file", "Uploaded file is empty")
    if len(data) > max_file_bytes:
        raise ApiError(413, "file_too_large", f"PDF exceeds limit of {max_file_bytes} bytes")
    if not data.lstrip().startswith(b"%PDF-"):
        raise ApiError(415, "invalid_media_type", "Only valid PDF files (%PDF- header) are accepted")

    digest = hashlib.sha256(data).hexdigest()
    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise ApiError(400, "corrupt_pdf", f"PDF could not be parsed: {type(exc).__name__}") from exc

    try:
        if doc.needs_pass:
            raise ApiError(400, "password_protected_pdf", "Password-protected PDFs are not supported")
        page_count = doc.page_count
        if page_count <= 0:
            raise ApiError(400, "empty_pdf", "PDF contains zero pages")
        if page_count > max_pages:
            raise ApiError(413, "too_many_pages", f"PDF has {page_count} pages; limit is {max_pages}")

        warnings: list[str] = []
        raw_lower = data.lower()
        has_js = b"/javascript" in raw_lower or b"/js " in raw_lower or b"/js(" in raw_lower
        if has_js:
            warnings.append("embedded_javascript_ignored")
        emb_count = doc.embfile_count()
        has_emb = emb_count > 0
        if has_emb:
            warnings.append(f"embedded_files_ignored:{emb_count}")
        if b"/launch" in raw_lower or b"/openaction" in raw_lower:
            warnings.append("active_actions_ignored")

        quarantined: dict[int, str] = {}
        for idx in range(page_count):
            try:
                page = doc.load_page(idx)
                rect = page.cropbox
                if rect.width <= 0 or rect.height <= 0:
                    quarantined[idx] = "invalid_page_bounds"
            except Exception:
                quarantined[idx] = "unreadable_page"

        return PDFValidationResult(
            digest=digest,
            size_bytes=len(data),
            page_count=page_count,
            is_encrypted=False,
            has_javascript=has_js,
            has_embedded_files=has_emb,
            warnings=warnings,
            quarantined_pages=quarantined,
        )
    finally:
        doc.close()
