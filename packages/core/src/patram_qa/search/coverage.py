"""Corpus coverage check required before global counts, extrema, or absence statements."""

from __future__ import annotations

from dataclasses import dataclass, field

from patram_qa.contracts.documents import Version, VersionStatus


@dataclass(frozen=True)
class CoverageReport:
    complete: bool
    active_versions: int
    total_versions: int
    incomplete_version_ids: list[str] = field(default_factory=list)
    failed_pages: dict[str, list[int]] = field(default_factory=dict)
    reason: str = ""


def check_corpus_coverage(versions: list[Version]) -> CoverageReport:
    incomplete: list[str] = []
    failed_pages: dict[str, list[int]] = {}
    active = 0
    for v in versions:
        if v.status == VersionStatus.RETIRED:
            continue
        if v.status == VersionStatus.ACTIVE and not v.failed_pages:
            active += 1
        else:
            incomplete.append(str(v.id))
            if v.failed_pages:
                failed_pages[str(v.id)] = list(v.failed_pages)
    if not versions:
        return CoverageReport(False, 0, 0, [], {}, "no_versions_in_scope")
    if incomplete:
        return CoverageReport(
            False, active, active + len(incomplete), incomplete, failed_pages, "incomplete_corpus_processing"
        )
    return CoverageReport(True, active, active, [], {}, "complete")
