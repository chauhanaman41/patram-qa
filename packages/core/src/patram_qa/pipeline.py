"""End-to-end document ingestion and verified question-answering pipeline (no HTTP imports)."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from decimal import Decimal
from typing import Any
from uuid import UUID

from patram_qa.contracts.answer import (
    MISSING_ANSWER_TEXT,
    Answer,
    AnswerStatus,
    Citation,
    ClaimOutput,
    FormulaNode,
    ViewRef,
)
from patram_qa.contracts.common import NormalizedBox, canonical_digest, new_uuid, utc_now
from patram_qa.contracts.documents import (
    Collection,
    Document,
    Page,
    Snapshot,
    SnapshotState,
    Version,
    VersionStatus,
)
from patram_qa.contracts.errors import ApiError
from patram_qa.contracts.events import StageTraceEvent
from patram_qa.contracts.evidence import (
    Anchor,
    AnchorRole,
    Cell,
    Chunk,
    Claim,
    ClaimStatus,
    Edge,
    Region,
    RegionKind,
    Value,
)
from patram_qa.contracts.query import QueryIntent, QueryPlan
from patram_qa.contracts.views import DatasetField, FieldRole, FieldType
from patram_qa.evidence.tables import TableCellSpec, build_table_occupancy
from patram_qa.ingest.layout import build_layout
from patram_qa.ingest.reading_order import detect_repeated_furniture, link_captions, link_footnotes
from patram_qa.ingest.render import render_crop, render_page
from patram_qa.ingest.validate import validate_pdf_bytes
from patram_qa.language.glossary import ScopedGlossary, default_glossary
from patram_qa.language.protect import extract_exact_codes
from patram_qa.language.translate import GlossaryPivotTranslator, IndicPivotTranslator
from patram_qa.presentation.datasets import build_dataset_from_claims
from patram_qa.presentation.rank_views import rank_views, validate_and_build_view_plan
from patram_qa.readers.base import Reader, ReaderRequest
from patram_qa.readers.native import NativePyMuPDFReader
from patram_qa.readers.patram import PatramClientConfig, PatramReader
from patram_qa.reasoning.compose import compile_citations, compose_answer
from patram_qa.reasoning.localize import localize_output
from patram_qa.reasoning.operators import apply_operator
from patram_qa.reasoning.plan import QwenPlanner, RuleGlossaryPlanner
from patram_qa.reasoning.verify import hard_gate_claim
from patram_qa.runtime.settings import Settings
from patram_qa.runtime.traces import TraceStore
from patram_qa.search.chunk import chunk_prose, chunk_table_rows
from patram_qa.search.coverage import check_corpus_coverage
from patram_qa.search.index import HybridSearchIndex
from patram_qa.storage.objects import LocalObjectStore
from patram_qa.storage.snapshots import verify_snapshot_counts
from patram_qa.storage.sqlite_local import LocalRepository

_PERIOD_RE = re.compile(r"\b((?:FY\s?)?(?:19|20)\d{2}(?:[-/]\d{2,4})?)\b", re.IGNORECASE)
_EXCL_RE = re.compile(r"\b(exclud\w+\s+[A-Za-z ]{2,30}|subject to\s+[A-Za-z0-9 ]{2,30})\b", re.IGNORECASE)


@dataclass
class IngestOutcome:
    version: Version
    snapshot: Snapshot
    page_count: int
    region_count: int
    claim_count: int
    chunk_count: int
    warnings: list[str]


class PatramService:
    """Domain orchestrator shared by FastAPI, CLI, and Celery/local workers."""

    def __init__(
        self,
        settings: Settings,
        repo: LocalRepository,
        objects: LocalObjectStore,
        *,
        traces: TraceStore | None = None,
        glossary: ScopedGlossary | None = None,
        patram_reader: Reader | None = None,
    ) -> None:
        self.settings = settings
        self.repo = repo
        self.objects = objects
        self.traces = traces or TraceStore()
        self.glossary = glossary or default_glossary()
        self.translator: GlossaryPivotTranslator = (
            IndicPivotTranslator(self.glossary)
            if settings.inference.use_indictrans
            else GlossaryPivotTranslator(self.glossary)
        )
        self.qwen = QwenPlanner() if settings.inference.use_qwen else None
        self.planner = RuleGlossaryPlanner(self.glossary)
        self.native_reader = NativePyMuPDFReader()
        cfg = settings.inference
        if cfg.reader not in ("native", "local", "http"):
            raise ValueError("Unknown reader profile")
        if not patram_reader and cfg.reader != "native":
            patram_reader = PatramReader(
                PatramClientConfig(
                    model_root=cfg.model_root,
                    model_revision=cfg.model_revision,
                    precision=cfg.precision,
                    adapter_path=cfg.adapter_path,
                    adapter_revision=cfg.adapter_revision,
                    endpoint=cfg.model_endpoint if cfg.reader == "http" else None,
                    timeout_seconds=cfg.timeout_seconds,
                )
            )
        self.patram_reader = patram_reader

    def _visual_regions(self, png: bytes, page_id: UUID) -> list[Region]:
        assert self.patram_reader
        if self.settings.inference.precision == "nf4":
            return self._transcription(png, page_id)
        result = self.patram_reader.read(ReaderRequest("page", [str(page_id)], [png]))
        items = result.payload.get("regions")
        if result.errors or not isinstance(items, list) or not items:
            return self._transcription(png, page_id)
        regions: list[Region] = []
        for item in items:
            if (
                not isinstance(item, dict)
                or not isinstance(item.get("text"), str)
                or not item["text"].strip()
            ):
                continue
            try:
                box = NormalizedBox.from_list(item["box"])
                if box.area() <= 0:
                    continue
                kind = RegionKind(item["kind"])
            except (KeyError, TypeError, ValueError):
                continue
            regions.append(
                Region(
                    page_id=page_id,
                    kind=kind,
                    order_index=len(regions),
                    raw_text=item["text"],
                    polygon=box.to_polygon(),
                    source_task="page",
                    geometry_provider="patram",
                    metadata={"response_digest": result.raw_artifact_digest},
                )
            )
        if not regions:
            return self._transcription(png, page_id)
        return regions

    def _transcription(self, png: bytes, page_id: UUID) -> list[Region]:
        assert self.patram_reader
        read = self.patram_reader.read(
            ReaderRequest("transcribe", [str(page_id)], [png], max_output_tokens=2048)
        )
        if not read.raw_text.strip() or read.output_tokens >= 2048:
            raise ApiError(503, "incomplete_read", "Patram transcription empty or truncated")
        return [
            Region(
                page_id=page_id,
                kind=RegionKind.PARAGRAPH,
                order_index=0,
                polygon=NormalizedBox.from_list([0.0, 0.0, 1.0, 1.0]).to_polygon(),
                raw_text=read.raw_text,
                source_task="transcribe",
                geometry_provider="whole_page",
                metadata={"response_digest": read.raw_artifact_digest},
            )
        ]

    def _verify_image(
        self, version: Version, anchor: Anchor, question: str, claim: Claim, value: Value | None
    ) -> bool:
        assert self.patram_reader
        index = anchor.page_number - 1
        overview = self.objects.get_bytes(f"rendered/{version.id}/p{index:04d}.png")
        crop = render_crop(
            self.objects.get_bytes(version.object_key),
            index,
            anchor.polygon.bbox(),
            dpi=self.settings.ingest.crop_dpi,
            pad_pt=0 if claim.verifier_revision == "scan_grid_v1" else self.settings.ingest.crop_pad_pt,
        )
        if self.settings.inference.precision == "nf4" and value and value.decimal_string is not None:
            reread = self.patram_reader.read(
                ReaderRequest(
                    "read_value",
                    ["detail"],
                    [crop.png_bytes],
                    context={"row": claim.subject_id, "column": claim.predicate},
                    max_output_tokens=32,
                )
            )
            observed = reread.raw_text.strip().replace(",", "")
            return bool(re.fullmatch(r"[+-]?\d+(?:\.\d+)?", observed)) and Decimal(observed) == Decimal(
                value.decimal_string
            )
        response = self.patram_reader.read(
            ReaderRequest(
                "verify",
                ["overview", "detail"],
                [overview, crop.png_bytes],
                context={"question": question, "assertion": claim.text, "image_ids": ["overview", "detail"]},
                max_output_tokens=384,
            )
        )
        verdict = response.payload.get("verdict")
        if response.errors or verdict not in ("supported", "contradicted", "insufficient"):
            raise ApiError(503, "invalid_verification", "Patram produced an invalid verification response")
        return verdict == "supported" and response.payload.get("conflicting_slots") == []

    def create_collection(self, name: str, locale: str = "en") -> Collection:
        col = Collection(workspace_id=self.settings.workspace_id, name=name, locale=locale)
        return self.repo.create_collection(col)

    def _quote_answer(
        self,
        question: str,
        plan: QueryPlan,
        snapshot: Snapshot,
        versions: list[Version],
        candidates: list[Chunk],
        trace_id: str,
    ) -> Answer | None:
        """Read shortlisted pages, then require exact text alignment and independent visual confirmation."""
        import fitz

        from patram_qa.ingest.coordinates import PageFrame

        assert self.patram_reader
        by_id = {v.id: v for v in versions}
        visited: set[tuple[UUID, int]] = set()
        supported: dict[str, Citation] = {}
        for chunk in candidates:
            key = (chunk.version_id, chunk.page_index)
            if key in visited or chunk.version_id not in by_id:
                continue
            if len(visited) >= self.settings.search.max_verify_groups:
                break
            visited.add(key)
            ver = by_id[chunk.version_id]
            idx = chunk.page_index
            png = self.objects.get_bytes(f"rendered/{ver.id}/p{idx:04d}.png")
            result = self.patram_reader.read(
                ReaderRequest(
                    "quote", ["overview"], [png], context={"question": question}, max_output_tokens=128
                )
            )
            quote = result.raw_text.strip().strip('"')
            if not quote or quote.casefold() == "not found" or result.output_tokens >= 128:
                continue
            normalized = " ".join(quote.split()).casefold()
            if any(e.casefold() not in normalized for e in plan.entities) or any(
                code not in quote for code in plan.exact_codes
            ):
                continue
            if any(p.label.casefold().removeprefix("fy") not in normalized for p in plan.periods):
                continue
            data = self.objects.get_bytes(ver.object_key)
            with fitz.open(stream=data, filetype="pdf") as doc:
                page = doc[idx]
                matches = page.search_for(quote)
                if not matches or normalized not in " ".join(page.get_text().split()).casefold():
                    continue
                rect = matches[0]
                for other in matches[1:]:
                    rect |= other
                box = PageFrame.from_fitz_page(page, 120).pdf_rect_to_normalized(
                    (rect.x0, rect.y0, rect.x1, rect.y1)
                )
            crop = render_crop(data, idx, box, dpi=self.settings.ingest.crop_dpi)
            check = self.patram_reader.read(
                ReaderRequest(
                    "quote",
                    ["detail"],
                    [crop.png_bytes],
                    context={"question": question},
                    max_output_tokens=128,
                )
            )
            if " ".join(check.raw_text.strip().strip('"').split()).casefold() != normalized:
                continue
            folio = next((p.folio for p in self.repo.get_pages(ver.id) if p.pdf_index == idx), None)
            supported[normalized] = Citation(
                id=str(new_uuid()),
                version_id=str(ver.id),
                file=ver.filename,
                page=idx + 1,
                folio=folio,
                box=box.as_list(),
                role="text",
                quote=quote,
            )
        if len(supported) > 1:
            raise ApiError(
                409, "conflicting_quotes", "Narrow the document scope to disambiguate the evidence"
            )
        if not supported:
            return None
        citation = next(iter(supported.values()))
        return compose_answer(
            snapshot_id=str(snapshot.id),
            trace_id=trace_id,
            claims=[ClaimOutput(id="c1", text=citation.quote, citation_ids=[citation.id])],
            citations=[citation],
            model_revisions={"reader": self.patram_reader.model_revision},
        )

    def reindex(self, collection_id: UUID, *, swap: bool = False) -> dict[str, Any]:
        """Rebuild the searchable projection without reparsing or changing evidence IDs."""
        ws = self.settings.workspace_id
        col = self.repo.get_collection(ws, collection_id)
        if not col.active_snapshot_id:
            raise ApiError(409, "empty_index", "Collection has no active snapshot")
        old = self.repo.get_snapshot(ws, col.active_snapshot_id)
        for version_id in old.version_ids:
            self.repo.get_version(ws, version_id)
        source = self.repo.get_chunks_for_snapshot(old.id)
        remap = {c.id: new_uuid() for c in source}
        if (
            not source
            or len(remap) != len(source)
            or any(
                c.version_id not in old.version_ids
                or not c.search_text.strip()
                or (c.parent_id and c.parent_id not in remap)
                or set(c.dependency_chunk_ids) - remap.keys()
                for c in source
            )
        ):
            raise ApiError(409, "invalid_index", "Empty projection or broken chunk links")
        active = old.id
        if swap:
            fresh = Snapshot(
                workspace_id=ws,
                collection_id=collection_id,
                version_ids=old.version_ids,
                index_generation=old.index_generation + 1,
                model_digest=old.model_digest,
                config_digest=old.config_digest,
                state=SnapshotState.BUILDING,
            )
            self.repo.create_snapshot(fresh)
            rows = [
                c.model_copy(
                    update={
                        "id": remap[c.id],
                        "snapshot_id": fresh.id,
                        "parent_id": remap[c.parent_id] if c.parent_id else None,
                        "dependency_chunk_ids": [remap[i] for i in c.dependency_chunk_ids],
                    }
                )
                for c in source
            ]
            for version_id in old.version_ids:
                self.repo.save_evidence_bundle(
                    version_id, chunks=[c for c in rows if c.version_id == version_id]
                )
            actual = self.repo.get_chunks_for_snapshot(fresh.id)
            if {c.id: c for c in actual} != {c.id: c for c in rows}:
                raise ApiError(409, "invalid_index", "Persisted projection differs")
            self.repo.activate_snapshot_atomic(
                ws,
                collection_id,
                fresh.id,
                coverage={**old.coverage, "chunk_count": len(actual)},
                expected_revision=col.revision,
            )
            active = fresh.id
        return {
            "collection": col.name,
            "snapshot_id": str(active),
            "chunk_count": len(source),
            "verified": True,
            "swapped": swap,
        }

    def ingest_pdf(
        self,
        collection_id: UUID,
        pdf_bytes: bytes,
        filename: str,
        *,
        title: str | None = None,
        issuer: str = "",
        revision_label: str = "v1",
        rights: str = "owner_local",
        require_patram: bool = False,
    ) -> IngestOutcome:
        """Execute full guide-03 stage pipeline: validate -> render -> layout -> read -> reconcile -> project -> index -> verify -> activate."""
        ws = self.settings.workspace_id
        col = self.repo.get_collection(ws, collection_id)
        if require_patram and self.patram_reader is None:
            raise ApiError(503, "patram_unavailable", "Set PATRAM_READER to local or http")

        val = validate_pdf_bytes(
            pdf_bytes,
            max_file_bytes=self.settings.ingest.max_file_bytes,
            max_pages=self.settings.ingest.max_pages,
        )
        existing = self.repo.find_version_by_digest(ws, collection_id, val.digest)
        if existing is not None and existing.status == VersionStatus.ACTIVE and col.active_snapshot_id:
            snap = (
                self.repo.get_snapshot(ws, col.active_snapshot_id)
                if col.active_snapshot_id
                else Snapshot(
                    workspace_id=ws,
                    collection_id=collection_id,
                    version_ids=[existing.id],
                    state=SnapshotState.ACTIVE,
                )
            )
            return IngestOutcome(existing, snap, existing.page_count, 0, 0, 0, ["duplicate_digest_reused"])

        object_key, _ = self.objects.put_immutable(pdf_bytes, ext="pdf")
        doc = Document(workspace_id=ws, collection_id=collection_id, title=title or filename, issuer=issuer)
        self.repo.upsert_document(doc)
        ver = Version(
            workspace_id=ws,
            collection_id=collection_id,
            document_id=doc.id,
            source_digest=val.digest,
            object_key=object_key,
            filename=filename,
            revision_label=revision_label,
            page_count=val.page_count,
            rights=rights,
            status=VersionStatus.PROCESSING,
            failed_pages=sorted(val.quarantined_pages.keys()),
        )
        self.repo.save_version(ver)

        # Build candidate snapshot including all prior active versions + this version
        prior_ids: list[UUID] = []
        if col.active_snapshot_id:
            prior_snap = self.repo.get_snapshot(ws, col.active_snapshot_id)
            for pid in prior_snap.version_ids:
                try:
                    pv = self.repo.get_version(ws, pid)
                    if pv.status != VersionStatus.RETIRED:
                        prior_ids.append(pid)
                except ApiError:
                    pass
        new_gen = 1
        if col.active_snapshot_id:
            new_gen = self.repo.get_snapshot(ws, col.active_snapshot_id).index_generation + 1
        snap = Snapshot(
            workspace_id=ws,
            collection_id=collection_id,
            version_ids=sorted(set([*prior_ids, ver.id]), key=str),
            index_generation=new_gen,
            model_digest=self.patram_reader.model_revision if self.patram_reader else "native_pymupdf",
            config_digest=self.settings.config_hash(),
            state=SnapshotState.BUILDING,
        )
        self.repo.create_snapshot(snap)

        pages: list[Page] = []
        pages_regions: dict[int, list[Region]] = {}
        all_edges: list[Edge] = []
        all_values: list[Value] = []
        all_cells: list[Cell] = []
        all_anchors: list[Anchor] = []
        all_claims: list[Claim] = []
        all_chunks: list[Chunk] = []
        failed_pages = set(val.quarantined_pages.keys())

        # Carry forward chunks from prior versions into new snapshot
        if col.active_snapshot_id:
            old_chunks = [
                c
                for c in self.repo.get_chunks_for_snapshot(col.active_snapshot_id)
                if c.version_id in prior_ids
            ]
            ids = {c.id: new_uuid() for c in old_chunks}
            for old_ch in old_chunks:
                all_chunks.append(
                    old_ch.model_copy(
                        update={
                            "snapshot_id": snap.id,
                            "id": ids[old_ch.id],
                            "parent_id": ids[old_ch.parent_id] if old_ch.parent_id else None,
                            "dependency_chunk_ids": [ids[x] for x in old_ch.dependency_chunk_ids],
                        }
                    )
                )

        for idx in range(val.page_count):
            if idx in failed_pages:
                continue
            rendered = render_page(
                pdf_bytes,
                idx,
                dpi=self.settings.ingest.page_dpi,
                max_tile_pixels=self.settings.ingest.max_tile_pixels,
            )
            self.objects.put_bytes(
                f"rendered/{ver.id}/p{idx:04d}.png", rendered.png_bytes, expected_sha256=rendered.sha256
            )
            page_id = new_uuid()
            native = self.native_reader.extract_page(
                pdf_bytes, page_id, idx, dpi=self.settings.ingest.page_dpi
            )
            if not rendered.is_blank and not any(r.raw_text.strip() for r in native.regions):
                from patram_qa.readers.scan import scan_regions

                grid_regions = scan_regions(render_page(pdf_bytes, idx, dpi=300).png_bytes, page_id)
                if grid_regions:
                    native.regions.extend(grid_regions)
                    val.warnings.append(f"page {idx + 1}: tesseract_grid")
            if self.patram_reader and not rendered.is_blank:
                visual = self._visual_regions(rendered.png_bytes, page_id)
                # Preserve one grid representation per table. Native grids provide independent geometry.
                if any(r.kind == RegionKind.TABLE for r in native.regions):
                    visual = [r for r in visual if r.kind != RegionKind.TABLE]
                layout = build_layout(visual, native.regions)
            else:
                layout = build_layout(native.regions)
            pages_regions[idx] = layout.regions
            all_edges.extend(layout.edges)
            folio = rendered.folio_label or native.folio
            pages.append(
                Page(
                    id=page_id,
                    version_id=ver.id,
                    pdf_index=idx,
                    folio=folio,
                    cropbox=rendered.frame.cropbox,
                    mediabox=rendered.frame.mediabox,
                    rotation=rendered.frame.rotation,
                    width_pt=rendered.frame.display_width_pt,
                    height_pt=rendered.frame.display_height_pt,
                    render_sha=rendered.sha256,
                    transform=rendered.frame.to_metadata(),
                    status="ok",
                    is_blank=rendered.is_blank,
                )
            )

        # Repeated header/footer suppression across >=5 pages while keeping unique legal qualifiers
        cleaned_by_page = detect_repeated_furniture(pages_regions)
        page_by_idx = {p.pdf_index: p for p in pages}
        all_regions: list[Region] = []

        for idx, regs in sorted(cleaned_by_page.items()):
            page = page_by_idx[idx]
            all_regions.extend(regs)
            all_edges.extend(link_captions(regs))
            fn_edges, _ = link_footnotes(regs)
            all_edges.extend(fn_edges)

            # Collect page footnotes & table unit hint for claim attachment
            page_footnotes = [
                r
                for r in regs
                if r.kind in {RegionKind.FOOTNOTE, RegionKind.NOTE} and not r.is_repeated_furniture
            ]
            page_qualifiers = [f.raw_text.strip() for f in page_footnotes]
            period_hits = sorted(
                {m.group(1).replace(" ", "").upper() for r in regs for m in _PERIOD_RE.finditer(r.raw_text)}
            )
            default_period = period_hits[0] if len(period_hits) == 1 else ""

            parent_chunk_id = new_uuid()
            body_text_parts = [r.raw_text for r in regs if not r.is_repeated_furniture and r.raw_text.strip()]
            full_page_text = "\n\n".join(body_text_parts)
            if full_page_text.strip():
                all_chunks.append(
                    Chunk(
                        id=parent_chunk_id,
                        snapshot_id=snap.id,
                        version_id=ver.id,
                        page_index=idx,
                        region_ids=[r.id for r in regs],
                        kind="page_parent",
                        title=doc.title,
                        header_path=f"{doc.title} · p.{page.page_number}",
                        exact_codes=extract_exact_codes(full_page_text),
                        fiscal_period=default_period or None,
                        search_text=full_page_text,
                        raw_text=full_page_text,
                        token_count=len(full_page_text.split()),
                        is_standalone=True,
                        metadata={"folio": page.folio},
                    )
                )

            # Chunk prose blocks structurally and build simple text/numeric claims anchored to exact regions
            for r in regs:
                if r.is_repeated_furniture or not r.raw_text.strip():
                    continue
                if r.kind == RegionKind.TABLE:
                    rows_raw = [line.split(" | ") for line in r.raw_text.splitlines() if line.strip()]
                    if rows_raw:
                        specs: list[TableCellSpec] = []
                        for ri, rvals in enumerate(rows_raw):
                            for ci, cell_txt in enumerate(rvals):
                                specs.append(
                                    TableCellSpec(
                                        row0=ri,
                                        col0=ci,
                                        raw_value=cell_txt.strip(),
                                        is_header=(ri == 0),
                                        box=NormalizedBox.from_list(r.metadata["cell_boxes"][ri][ci])
                                        if r.source_task == "scan_grid"
                                        else r.polygon.bbox(),
                                    )
                                )
                        parsed = build_table_occupancy(
                            r.id, doc.title, specs, table_unit=self._detect_unit(full_page_text)
                        )
                        all_cells.extend(parsed.cells)
                        all_values.extend(parsed.values.values())
                        all_chunks.extend(
                            chunk_table_rows(
                                parsed,
                                snapshot_id=snap.id,
                                version_id=ver.id,
                                page_index=idx,
                                parent_id=parent_chunk_id,
                                issuer=issuer,
                                exclusions=page_qualifiers,
                            )
                        )
                        # Create supported leaf claims for numeric table cells
                        for cell in parsed.cells:
                            if cell.is_header or cell.is_subtotal or not cell.value_id:
                                continue
                            v = parsed.values[str(cell.value_id)]
                            if v.decimal_string is None:
                                continue
                            hp = parsed.header_paths.get(str(cell.id), [])
                            ent_cand = hp[-1] if hp else ""
                            col_hdr = hp[0] if len(hp) > 1 else ""
                            per = default_period
                            pm = _PERIOD_RE.search(col_hdr)
                            if pm:
                                per = pm.group(1).replace(" ", "").upper()
                            anchors_for_claim = [
                                Anchor(
                                    version_id=ver.id,
                                    page_id=page.id,
                                    page_number=page.page_number,
                                    folio=page.folio,
                                    region_id=r.id,
                                    cell_id=cell.id,
                                    quote=f"{ent_cand} {cell.raw_value}".strip(),
                                    polygon=cell.polygon if r.source_task == "scan_grid" else r.polygon,
                                    role=AnchorRole.VALUE,
                                )
                            ]
                            for fn in page_footnotes:
                                anchors_for_claim.append(
                                    Anchor(
                                        version_id=ver.id,
                                        page_id=page.id,
                                        page_number=page.page_number,
                                        folio=page.folio,
                                        region_id=fn.id,
                                        quote=fn.raw_text.strip(),
                                        polygon=fn.polygon,
                                        role=AnchorRole.FOOTNOTE,
                                    )
                                )
                            all_anchors.extend(anchors_for_claim)
                            all_claims.append(
                                Claim(
                                    subject_id=ent_cand or doc.title,
                                    predicate=col_hdr or "value",
                                    value_id=v.id,
                                    text=f"{ent_cand} {col_hdr}: {cell.raw_value}".strip(),
                                    qualifiers=page_qualifiers,
                                    scope={
                                        "entity": ent_cand,
                                        "metric": col_hdr,
                                        "period": per,
                                        "unit": v.unit or "",
                                        "code": (
                                            extract_exact_codes(ent_cand + " " + cell.raw_value) or [""]
                                        )[0],
                                    },
                                    status=ClaimStatus.SUPPORTED,
                                    verifier_revision="scan_grid_v1"
                                    if r.source_task == "scan_grid"
                                    else "native_table_v1",
                                    primary_region_id=r.id,
                                    anchor_ids=[a.id for a in anchors_for_claim],
                                    anchor_roles={str(a.id): a.role for a in anchors_for_claim},
                                    is_subtotal=cell.is_subtotal,
                                )
                            )
                else:
                    prose_chunks = chunk_prose(
                        r.raw_text,
                        snapshot_id=snap.id,
                        version_id=ver.id,
                        page_index=idx,
                        parent_id=parent_chunk_id,
                        region_ids=[r.id],
                        title=doc.title,
                        header_path=f"{doc.title} · p.{page.page_number}",
                    )
                    all_chunks.extend(prose_chunks)

        ver = ver.model_copy(
            update={
                "status": VersionStatus.PARTIAL if failed_pages else VersionStatus.ACTIVE,
                "failed_pages": sorted(failed_pages),
                "updated_at": utc_now(),
            }
        )
        self.repo.save_version(ver)
        self.repo.save_evidence_bundle(
            ver.id,
            pages=pages,
            regions=all_regions,
            cells=all_cells,
            values=all_values,
            anchors=all_anchors,
            claims=all_claims,
            edges=all_edges,
            chunks=all_chunks,
        )

        # Verify counts before atomic snapshot activation
        check = verify_snapshot_counts(
            expected_pages=val.page_count - len(failed_pages),
            indexed_pages=len(pages),
            chunk_count=len(all_chunks),
            claim_count=len(all_claims),
        )
        if not check.ok:
            raise ApiError(500, "snapshot_verification_failed", f"Snapshot checks failed: {check.errors}")

        snap_updated = snap.model_copy(
            update={
                "coverage": {
                    "page_count": val.page_count,
                    "indexed_pages": len(pages),
                    "failed_pages": sorted(failed_pages),
                    "chunk_count": len(all_chunks),
                    "claim_count": len(all_claims),
                }
            }
        )
        self.repo.activate_snapshot_atomic(
            ws, collection_id, snap_updated.id, coverage=snap_updated.coverage, expected_revision=col.revision
        )
        snap_updated = self.repo.get_snapshot(ws, snap_updated.id)
        return IngestOutcome(
            ver, snap_updated, len(pages), len(all_regions), len(all_claims), len(all_chunks), val.warnings
        )

    @staticmethod
    def _detect_unit(text: str) -> str | None:
        m = re.search(
            r"\b(INR\s+crores?|INR\s+lakhs?|Rs\.?\s*crores?|USD\s+millions?|crores?|lakhs?|thousands?)\b",
            text,
            re.IGNORECASE,
        )
        return m.group(1) if m else None

    def answer_question(
        self,
        collection_id: UUID,
        raw_question: str,
        *,
        version_ids: list[UUID] | None = None,
        snapshot_id: UUID | None = None,
        response_locale: str | None = None,
        requested_view: int | str | None = "auto",
        parameters: dict[str, Any] | None = None,
        prior_answer_id: str | None = None,
        trace_id: str | None = None,
    ) -> Answer:
        """Execute full guide-05 QA flow returning literal 'not found' whenever evidence is insufficient."""
        t0 = time.perf_counter()
        ws = self.settings.workspace_id
        tid = trace_id or str(new_uuid())
        col = self.repo.get_collection(ws, collection_id)
        snap_uuid = snapshot_id or col.active_snapshot_id
        if snap_uuid is None:
            raise ApiError(503, "incomplete_corpus", "Collection has no active snapshot yet")
        snap = self.repo.get_snapshot(ws, snap_uuid)
        if snap.collection_id != collection_id or (
            version_ids is not None and (not version_ids or not set(version_ids) <= set(snap.version_ids))
        ):
            raise ApiError(409, "invalid_scope", "Choose versions belonging to this collection snapshot")

        # Verify corpus coverage before global/negative operations
        scoped_vids = [UUID(str(v)) for v in (version_ids or snap.version_ids)]
        versions = [self.repo.get_version(ws, vid) for vid in scoped_vids]
        cov = check_corpus_coverage(versions)
        if not cov.complete:
            raise ApiError(
                503,
                "incomplete_corpus",
                f"Incomplete corpus processing: {cov.reason}",
                fields={"incomplete_versions": cov.incomplete_version_ids, "failed_pages": cov.failed_pages},
            )

        plan: QueryPlan = self.planner.plan(
            raw_question,
            response_locale=response_locale,
            requested_view=requested_view,
            prior_answer_id=prior_answer_id,
            parameters=parameters,
        )
        self.traces.record(
            StageTraceEvent(
                trace_id=tid,
                stage="plan",
                input_digest=canonical_digest(raw_question),
                snapshot_id=str(snap.id),
                provider=plan.planner_provider,
                decision=plan.intent.value,
                latency_ms=(time.perf_counter() - t0) * 1000.0,
            )
        )

        if plan.intent == QueryIntent.CLARIFY and plan.ambiguous_choices:
            ans = Answer(
                snapshot_id=str(snap.id),
                trace_id=tid,
                status=AnswerStatus.CLARIFYING,
                answer="Please clarify which reference or scope you mean.",
                clarification_choices=plan.ambiguous_choices,
                locale=plan.response_locale,
            )
            self.repo.save_answer(ws, collection_id, ans, [str(v.id) for v in versions])
            return ans

        # Build multilingual search variants (max 3)
        variants = self.translator.build_search_variants(raw_question)
        if self.qwen:
            # Generated terms can nominate evidence, never change the user's required slots.
            proposed = self.qwen.plan(raw_question)
            extra = " ".join(
                [*proposed.entities, proposed.metric or "", *[p.label for p in plan.periods]]
            ).strip()
            if extra and extra not in variants:
                variants = [*variants[:2], extra]
            self.traces.record(
                StageTraceEvent(
                    trace_id=tid,
                    stage="plan",
                    input_digest=canonical_digest(raw_question),
                    snapshot_id=str(snap.id),
                    provider=self.qwen.provider,
                    decision="retrieval expansion only",
                    latency_ms=(time.perf_counter() - t0) * 1000.0,
                )
            )
        chunks = self.repo.get_chunks_for_snapshot(snap.id)
        idx = HybridSearchIndex(
            chunks,
            k1=self.settings.search.bm25_k1,
            b=self.settings.search.bm25_b,
            neural=self.settings.search.neural,
        )
        search_hit = idx.query(
            variants,
            snapshot_id=snap.id,
            allowed_version_ids={str(v.id) for v in versions},
            exact_codes=plan.exact_codes,
            hits_per_channel=self.settings.search.hits_per_channel,
            rrf_k=self.settings.search.rrf_k,
            rerank_top_k=self.settings.search.rerank_top_k,
            expand_top_k=self.settings.search.expand_top_k,
            enable_page_support_bonus=self.settings.search.enable_page_support_bonus,
            enable_page_diversity=self.settings.search.enable_page_diversity,
        )
        self.traces.record(
            StageTraceEvent(
                trace_id=tid,
                stage="retrieve",
                snapshot_id=str(snap.id),
                candidates_before=[str(c.chunk.id) for c in search_hit.fused_candidates[:20]],
                candidates_after=[c.chunk_id for c in search_hit.reranked[:12]],
                provider="bm25+bge_m3+bge_reranker"
                if self.settings.search.neural
                else "bm25+lexical_hash_dense+feature_cross_reranker",
                decision=f"groups={len(search_hit.groups)}",
            )
        )

        # Match structured claims against query plan with hard slot gate
        claims = self.repo.get_claims_for_versions(scoped_vids)
        values = self.repo.get_values_for_versions(scoped_vids)
        anchors_map = self.repo.get_anchors_for_versions(scoped_vids)
        filename_map = {str(v.id): v.filename for v in versions}
        resolved_anchor_ids = set(anchors_map.keys())

        matched_claims: list[tuple[Claim, Value | None]] = []
        for cl in claims:
            if not plan.metric and not plan.exact_codes:
                continue
            if cl.is_subtotal and plan.operation in {"sum", "max", "min", "difference", "growth"}:
                continue
            val = values.get(str(cl.value_id)) if cl.value_id else None
            # Hard gate every required slot independently (similarity cannot bypass)
            vr = hard_gate_claim(plan, cl, value=val, resolved_anchor_ids=resolved_anchor_ids)
            if vr.hard_valid:
                matched_claims.append((cl, val))

        matched_claims = [(cl, v) for cl, v in matched_claims if cl.status == ClaimStatus.SUPPORTED]
        if self.patram_reader:
            by_version = {v.id: v for v in versions}
            verified = []
            for claim, value in matched_claims:
                anchor = anchors_map[str(claim.anchor_ids[0])]
                if self._verify_image(by_version[anchor.version_id], anchor, raw_question, claim, value):
                    verified.append((claim, value))
            if len(verified) != len(matched_claims) and plan.operation in {
                "difference",
                "growth",
                "sum",
                "min",
                "max",
                "trend",
                "compare",
            }:
                raise ApiError(503, "incomplete_verification", "Some operands could not be verified")
            matched_claims = verified
        required_periods = {p.label.upper().replace(" ", "").removeprefix("FY") for p in plan.periods}
        available_periods = {
            str(c.scope.get("period", "")).upper().replace(" ", "").removeprefix("FY")
            for c, _ in matched_claims
        }
        missing_entity = any(
            not any(str(c.scope.get("entity", "")).casefold() == entity.casefold() for c, _ in matched_claims)
            for entity in plan.entities
        )
        if not required_periods <= available_periods or missing_entity:
            matched_claims = []
        if plan.operation in {"difference", "growth"} and matched_claims:
            if (
                len(matched_claims) != 2
                or len(required_periods) != 2
                or len({(c.subject_id, v.unit if v else None) for c, v in matched_claims}) != 1
            ):
                raise ApiError(409, "ambiguous_operands", "Choose one entity and two comparable periods")
        if not matched_claims:
            if self.patram_reader and plan.operation == "lookup" and not plan.metric:
                quoted = self._quote_answer(
                    raw_question, plan, snap, versions, [r.fused.chunk for r in search_hit.reranked], tid
                )
                if quoted:
                    self.repo.save_answer(ws, collection_id, quoted, [str(v.id) for v in versions])
                    return quoted
            missing_ans = Answer(
                snapshot_id=str(snap.id),
                trace_id=tid,
                status=AnswerStatus.NOT_FOUND,
                answer=MISSING_ANSWER_TEXT,
                claims=[],
                citations=[],
                locale=plan.response_locale,
            )
            self.repo.save_answer(ws, collection_id, missing_ans, [str(v.id) for v in versions])
            return missing_ans

        # Execute allowlisted arithmetic for difference/growth/sum/max when applicable
        claim_outputs: list[ClaimOutput] = []
        used_anchors: list[Anchor] = []
        dataset_rows: list[dict[str, Any]] = []

        if plan.operation in {"difference", "growth"} and len(plan.periods) >= 2 and len(matched_claims) >= 2:
            ordered = sorted(matched_claims, key=lambda pair: str(pair[0].scope.get("period", "")))
            c0, v0 = ordered[0]
            c1, v1 = ordered[-1]
            if v0 and v1 and v0.decimal_string is not None and v1.decimal_string is not None:
                op_res = apply_operator(
                    plan.operation,
                    [Decimal(v0.decimal_string), Decimal(v1.decimal_string)],
                    operand_ids=[str(c0.id), str(c1.id)],
                    unit=v1.unit or v0.unit,
                    round_dp=2 if plan.operation == "growth" else None,
                )
                for aid in (*c0.anchor_ids, *c1.anchor_ids):
                    if str(aid) in anchors_map:
                        used_anchors.append(anchors_map[str(aid)])
                ent_lbl = plan.entities[0] if plan.entities else c1.subject_id
                metric_lbl = plan.metric or c1.predicate
                txt = (
                    f"{ent_lbl} {metric_lbl} changed by {op_res.value} {op_res.unit or ''} "
                    f"from {c0.scope.get('period')} ({v0.decimal_string}) to {c1.scope.get('period')} ({v1.decimal_string})."
                ).strip()
                loc_txt, notice, _ = localize_output(txt, plan.response_locale, translator=self.translator)
                claim_outputs.append(
                    ClaimOutput(
                        id="c1",
                        text=loc_txt,
                        value=str(op_res.value) if op_res.value is not None else None,
                        unit=op_res.unit,
                        formula=FormulaNode(
                            op=op_res.op,
                            args=op_res.formula.get("args", []),
                            value=op_res.value,
                            unit=op_res.unit,
                            operand_ids=op_res.operand_ids,
                        ),
                        citation_ids=[str(a.id) for a in used_anchors],
                        warnings=op_res.warnings,
                    )
                )
                dataset_rows = [
                    {
                        "row_id": "r1",
                        "entity": ent_lbl,
                        "period": str(c0.scope.get("period")),
                        "value": float(v0.decimal_string),
                    },
                    {
                        "row_id": "r2",
                        "entity": ent_lbl,
                        "period": str(c1.scope.get("period")),
                        "value": float(v1.decimal_string),
                    },
                ]
                ds = build_dataset_from_claims(
                    dataset_rows,
                    fields=[
                        DatasetField(key="entity", semantic_type=FieldType.CATEGORY, role=FieldRole.ENTITY),
                        DatasetField(key="period", semantic_type=FieldType.ORDINAL, role=FieldRole.TIME),
                        DatasetField(
                            key="value",
                            semantic_type=FieldType.DECIMAL,
                            role=FieldRole.MEASURE,
                            unit=op_res.unit,
                        ),
                    ],
                    row_claim_ids={"r1": [str(c0.id)], "r2": [str(c1.id)]},
                    source_scope={"snapshot_id": str(snap.id)},
                )
                self.repo.save_dataset(ds)
                chosen_view_id = plan.requested_view if isinstance(plan.requested_view, int) else 17
                ranked = rank_views(
                    ds,
                    intent=plan.intent.value,
                    explicit_view_id=chosen_view_id if isinstance(plan.requested_view, int) else None,
                )
                selected_vid = ranked[0].id if ranked and ranked[0].eligible else 1
                vplan = validate_and_build_view_plan(
                    ds, view_id=selected_vid, dataset_digest=ds.digest, revision=1
                )
                citations = compile_citations(used_anchors, filename_map)
                ans = compose_answer(
                    snapshot_id=str(snap.id),
                    trace_id=tid,
                    claims=claim_outputs,
                    citations=citations,
                    dataset_id=ds.id,
                    view=ViewRef(
                        id=vplan.id,
                        revision=vplan.revision,
                        dataset_id=ds.id,
                        mark_ids=[m.id for m in vplan.marks],
                        reason=vplan.reason,
                    ),
                    locale=plan.response_locale,
                    localization_notice=notice,
                    model_revisions={
                        "reader": self.patram_reader.model_revision
                        if self.patram_reader
                        else "native_pymupdf"
                    },
                )
                self.repo.save_view_plan(ans.id, vplan)
                self.repo.save_answer(ws, collection_id, ans, [str(v.id) for v in versions])
                return ans

        # Default direct lookup / multi-claim response
        cl_objs = matched_claims
        if plan.operation in {"sum", "max", "min"}:
            if len({v.unit for _, v in cl_objs if v}) != 1 or any(
                v is None or v.decimal_string is None for _, v in cl_objs
            ):
                raise ApiError(409, "incompatible_units", "Select comparable numeric records")
            keys = {(c.subject_id, c.predicate, c.scope.get("period")) for c, _ in cl_objs}
            if len(keys) != len(cl_objs):
                raise ApiError(409, "duplicate_operands", "Choose a single source version per measurement")
            amounts = [Decimal(v.decimal_string) for _, v in cl_objs if v and v.decimal_string is not None]
            if plan.operation in {"max", "min"}:
                best = (max if plan.operation == "max" else min)(amounts)
                cl_objs = [pair for pair, amount in zip(cl_objs, amounts, strict=True) if amount == best]
            else:
                ids = [str(c.id) for c, _ in cl_objs]
                unit_name = next(v.unit for _, v in cl_objs if v)
                total = apply_operator("sum", amounts, operand_ids=ids, unit=unit_name)
                operands = [anchors_map[str(a)] for c, _ in cl_objs for a in c.anchor_ids]
                claim_outputs.append(
                    ClaimOutput(
                        id="total",
                        text=f"Total {plan.metric}: {total.value} {unit_name or ''}.",
                        value=total.value,
                        unit=unit_name,
                        formula=FormulaNode(op="sum", args=[str(x) for x in amounts], operand_ids=ids),
                        citation_ids=[str(a.id) for a in operands],
                    )
                )
        row_cids: dict[str, list[str]] = {}
        for i, (cl, val) in enumerate(cl_objs, start=1):
            c_anchors = [anchors_map[str(a)] for a in cl.anchor_ids if str(a) in anchors_map]
            used_anchors.extend(c_anchors)
            vstr = (
                val.decimal_string
                if val and val.decimal_string is not None
                else (val.raw_string if val else None)
            )
            unit = val.unit if val else None
            excl_txt = f", {'; '.join(cl.qualifiers)}" if cl.qualifiers else ""
            raw_txt = f"{cl.text}{f' ({unit})' if unit else ''}{excl_txt}."
            loc_txt, notice, _ = localize_output(raw_txt, plan.response_locale, translator=self.translator)
            claim_outputs.append(
                ClaimOutput(
                    id=f"c{i}",
                    text=loc_txt,
                    value=vstr,
                    unit=unit,
                    exactness=val.exactness.value if val else "exact",
                    formula=FormulaNode(
                        op="lookup", args=[str(cl.id)], value=vstr, unit=unit, operand_ids=[str(cl.id)]
                    ),
                    citation_ids=[str(a.id) for a in c_anchors],
                )
            )
            rid = f"r{i}"
            row_cids[rid] = [str(cl.id)]
            dataset_rows.append(
                {
                    "row_id": rid,
                    "entity": str(cl.scope.get("entity", cl.subject_id)),
                    "period": str(cl.scope.get("period", "")),
                    "value": float(vstr) if vstr and re.match(r"^-?\d+(?:\.\d+)?$", vstr) else None,
                }
            )
        ds = build_dataset_from_claims(
            dataset_rows,
            fields=[
                DatasetField(key="entity", semantic_type=FieldType.CATEGORY, role=FieldRole.ENTITY),
                DatasetField(key="period", semantic_type=FieldType.ORDINAL, role=FieldRole.TIME),
                DatasetField(key="value", semantic_type=FieldType.DECIMAL, role=FieldRole.MEASURE),
            ],
            row_claim_ids=row_cids,
            source_scope={"snapshot_id": str(snap.id)},
        )
        self.repo.save_dataset(ds)
        ranked = rank_views(
            ds,
            intent=plan.intent.value,
            explicit_view_id=plan.requested_view if isinstance(plan.requested_view, int) else None,
        )
        sel_vid = ranked[0].id if ranked and ranked[0].eligible else 1
        vplan = validate_and_build_view_plan(ds, view_id=sel_vid, dataset_digest=ds.digest, revision=1)
        citations = compile_citations(used_anchors, filename_map)
        ans = compose_answer(
            snapshot_id=str(snap.id),
            trace_id=tid,
            claims=claim_outputs,
            citations=citations,
            dataset_id=ds.id,
            view=ViewRef(
                id=vplan.id,
                revision=vplan.revision,
                dataset_id=ds.id,
                mark_ids=[m.id for m in vplan.marks],
                reason=vplan.reason,
            ),
            locale=plan.response_locale,
            model_revisions={
                "reader": self.patram_reader.model_revision if self.patram_reader else "native_pymupdf"
            },
        )
        self.repo.save_view_plan(ans.id, vplan)
        self.repo.save_answer(ws, collection_id, ans, [str(v.id) for v in versions])
        return ans
