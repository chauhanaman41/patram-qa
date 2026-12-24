"""Claim compilation binding values/text to verified anchors and roles."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from patram_qa.contracts.evidence import Anchor, AnchorRole, Claim, ClaimStatus


def compile_claim(
    *,
    subject_id: str,
    predicate: str,
    primary_region_id: UUID,
    anchors: list[Anchor],
    value_id: UUID | None = None,
    text: str = "",
    qualifiers: list[str] | None = None,
    scope: dict[str, Any] | None = None,
    status: ClaimStatus = ClaimStatus.PROPOSED,
    verifier_revision: str = "unverified",
    is_subtotal: bool = False,
) -> Claim:
    roles = {str(a.id): a.role for a in anchors}
    if status == ClaimStatus.SUPPORTED and not any(
        r in {AnchorRole.VALUE, AnchorRole.TEXT, AnchorRole.OPERAND} for r in roles.values()
    ):
        raise ValueError("Supported claim requires a value, text, or operand anchor")
    return Claim(
        subject_id=subject_id,
        predicate=predicate,
        value_id=value_id,
        text=text,
        qualifiers=qualifiers or [],
        scope=scope or {},
        status=status,
        verifier_revision=verifier_revision,
        primary_region_id=primary_region_id,
        anchor_ids=[a.id for a in anchors],
        anchor_roles=roles,
        is_subtotal=is_subtotal,
    )
