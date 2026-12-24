"""Citation compilation and claim-grounded answer composition."""

from __future__ import annotations

from patram_qa.contracts.answer import (
    MISSING_ANSWER_TEXT,
    Answer,
    AnswerStatus,
    Citation,
    ClaimOutput,
    ViewRef,
)
from patram_qa.contracts.evidence import Anchor


def compile_citations(
    anchors: list[Anchor],
    filename_by_version: dict[str, str],
) -> list[Citation]:
    citations: list[Citation] = []
    seen_ids: set[str] = set()
    for a in anchors:
        cid = str(a.id)
        if cid in seen_ids:
            continue
        seen_ids.add(cid)
        box = a.polygon.bbox().as_list()
        citations.append(
            Citation(
                id=cid,
                version_id=str(a.version_id),
                file=filename_by_version.get(str(a.version_id), "document.pdf"),
                page=a.page_number,
                folio=a.folio,
                box=box,
                role=a.role.value,
                quote=a.quote or "",
                region_id=str(a.region_id),
                cell_id=str(a.cell_id) if a.cell_id else None,
                point_id=str(a.point_id) if a.point_id else None,
            )
        )
    return citations


def compose_answer(
    *,
    snapshot_id: str,
    trace_id: str,
    claims: list[ClaimOutput],
    citations: list[Citation],
    dataset_id: str | None = None,
    view: ViewRef | None = None,
    locale: str = "en",
    localization_notice: str | None = None,
    warnings: list[str] | None = None,
    confidence: float | None = None,
    model_revisions: dict[str, str] | None = None,
) -> Answer:
    """Compose verified answer; emits literal 'not found' if no supported claims remain."""
    if not claims or not citations:
        return Answer(
            snapshot_id=snapshot_id,
            trace_id=trace_id,
            status=AnswerStatus.NOT_FOUND,
            answer=MISSING_ANSWER_TEXT,
            claims=[],
            citations=[],
            locale=locale,
        )
    # Validate every claim citation resolves
    valid_cids = {c.id for c in citations}
    for cl in claims:
        missing = [cid for cid in cl.citation_ids if cid not in valid_cids]
        if missing:
            raise ValueError(f"Claim {cl.id} has unresolved citation pointers: {missing}")
    summary = " ".join(cl.text for cl in claims)
    return Answer(
        snapshot_id=snapshot_id,
        trace_id=trace_id,
        status=AnswerStatus.ANSWERED,
        answer=summary,
        dataset_id=dataset_id,
        claims=claims,
        citations=citations,
        view=view,
        locale=locale,
        localization_notice=localization_notice,
        warnings=list(warnings or []),
        confidence=confidence,
        model_revisions=dict(model_revisions or {}),
    )
