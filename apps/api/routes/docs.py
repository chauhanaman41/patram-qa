"""Repository documentation API serving real markdown guides from docs/."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter

from patram_qa.contracts.errors import ApiError

router = APIRouter(tags=["docs"])

_DOCS_ROOT = Path("docs").resolve()

_ALLOWLIST = [
    ("overview", "Overview & Quickstart", "Introduction", "../README.md"),
    ("01-product", "01 · Product & Architecture Decisions", "Specification", "01-product.md"),
    ("02-repository", "02 · Target Repository & Runtime", "Specification", "02-repository.md"),
    ("03-contracts", "03 · Records, API & Invariants", "Specification", "03-contracts.md"),
    ("04-documents", "04 · PDF Parsing, Tables & Charts", "Architecture", "04-documents.md"),
    ("05-answering", "05 · Multilingual Retrieval & Abstention", "Architecture", "05-answering.md"),
    ("06-training", "06 · Patram 1.5 LoRA Training", "Architecture", "06-training.md"),
    ("07-experience", "07 · Workbench UX & Accessibility", "Interface", "07-experience.md"),
    ("08-visualization", "08 · 100-View Visualization Engine", "Interface", "08-visualization.md"),
    ("09-evaluation", "09 · Evaluation & Release Gates", "Evaluation", "09-evaluation.md"),
    ("10-delivery", "10 · Delivery Milestones", "Operations", "10-delivery.md"),
    ("11-examples", "11 · Prompt Pack & Examples", "Architecture", "11-examples.md"),
    ("12-challenge-coverage", "12 · All 18 Challenge Checks", "Evaluation", "12-challenge-coverage.md"),
    ("build-log", "Build Log (Measured Evidence)", "Operations", "build-log.md"),
    ("limitations", "Release Limitations & Blockers", "Operations", "limitations.md"),
    ("operations", "Reproduction & Operations", "Operations", "operations.md"),
]


def _resolve_doc(slug: str) -> tuple[str, str, str, Path]:
    for item_slug, title, group, rel in _ALLOWLIST:
        if item_slug == slug:
            target = (_DOCS_ROOT / rel).resolve()
            return item_slug, title, group, target
    raise ApiError(404, "doc_not_found", f"Documentation page '{slug}' not found")


@router.get("/docs")
def list_docs() -> dict[str, object]:
    entries = []
    for slug, title, group, rel in _ALLOWLIST:
        p = (_DOCS_ROOT / rel).resolve()
        if p.is_file():
            entries.append({"slug": slug, "title": title, "group": group})
    return {"docs": entries}


@router.get("/docs/{slug}")
def get_doc(slug: str) -> dict[str, object]:
    item_slug, title, group, path = _resolve_doc(slug)
    if not path.is_file():
        raise ApiError(404, "doc_missing", f"Documentation file for '{slug}' is missing")
    return {
        "slug": item_slug,
        "title": title,
        "group": group,
        "content": path.read_text(encoding="utf-8"),
    }
