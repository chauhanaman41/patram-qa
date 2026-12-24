"""Native PyMuPDF extraction baseline and alignment word-box provider."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

import fitz

from patram_qa.contracts.common import NormalizedBox
from patram_qa.contracts.evidence import Region, RegionKind
from patram_qa.ingest.coordinates import PageFrame

_FOOTER_RE = re.compile(r"^\s*(?:page\s+)?\d{1,5}(?:\s+of\s+\d{1,5})?\s*$", re.IGNORECASE)
_FOOTNOTE_RE = re.compile(r"^(?:\[\d+\]|\d+[\.\)]\s|\*|†|‡|[¹²³⁴⁵⁶⁷⁸⁹])")
_TABLE_HINT_RE = re.compile(r"\btable\s+\d+|\bprofit\b|\brevenue\b|\bbalance sheet\b", re.IGNORECASE)


@dataclass
class NativeWord:
    text: str
    box: NormalizedBox
    block_no: int
    line_no: int
    word_no: int
    font_size: float = 0.0


@dataclass
class NativePageExtraction:
    pdf_index: int
    frame: PageFrame
    folio: str | None
    regions: list[Region]
    words: list[NativeWord]
    table_proposals: list[NormalizedBox] = field(default_factory=list)
    chart_proposals: list[NormalizedBox] = field(default_factory=list)
    vector_lines: list[dict[str, float]] = field(default_factory=list)
    image_boxes: list[NormalizedBox] = field(default_factory=list)
    min_font_size_pt: float = 0.0
    raw_digest: str = ""
    raw_tables: list[dict[str, Any]] = field(default_factory=list)


class NativePyMuPDFReader:
    """Independent native PDF reader extracting words, fonts, tables, vector lines, and images."""

    model_id = "native_pymupdf"
    model_revision = fitz.VersionBind

    def extract_page(
        self, pdf_bytes: bytes, page_id: UUID, pdf_index: int, *, dpi: int = 120
    ) -> NativePageExtraction:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        try:
            page = doc.load_page(pdf_index)
            frame = PageFrame.from_fitz_page(page, dpi=float(dpi))
            raw_dict = page.get_text("dict")
            raw_text_all = page.get_text("text")

            words: list[NativeWord] = []
            font_sizes: list[float] = []
            regions: list[Region] = []
            order_idx = 0

            # Compute span font sizes by block
            block_fonts: dict[int, list[float]] = {}
            for b in raw_dict.get("blocks", []):
                if b.get("type") != 0:
                    continue
                bno = int(b.get("number", 0))
                sizes: list[float] = []
                lines_text: list[str] = []
                for line in b.get("lines", []):
                    spans_text: list[str] = []
                    for span in line.get("spans", []):
                        sz = float(span.get("size", 0.0))
                        if sz > 0:
                            sizes.append(sz)
                            font_sizes.append(sz)
                        spans_text.append(span.get("text", ""))
                    if "".join(spans_text).strip():
                        lines_text.append("".join(spans_text))
                block_fonts[bno] = sizes
                text = "\n".join(lines_text).strip()
                if not text:
                    continue
                bbox = frame.display_rect_to_normalized(tuple(b["bbox"]))
                avg_font = sum(sizes) / len(sizes) if sizes else 10.0
                kind = self._classify_block(text, bbox, avg_font, max(font_sizes) if font_sizes else avg_font)
                regions.append(
                    Region(
                        page_id=page_id,
                        kind=kind,
                        order_index=order_idx,
                        polygon=bbox.to_polygon(),
                        pixel_transform=frame.to_metadata(),
                        raw_text=text,
                        source_task="native_page",
                        geometry_provider="native_pymupdf",
                        metadata={"block_no": bno, "avg_font_pt": round(avg_font, 2)},
                    )
                )
                order_idx += 1

            for w in page.get_text("words"):
                wx0, wy0, wx1, wy1, wtxt, bno, lno, wno = w[:8]
                wbox = frame.display_rect_to_normalized((wx0, wy0, wx1, wy1))
                sizes = block_fonts.get(int(bno), [10.0])
                words.append(
                    NativeWord(
                        text=str(wtxt),
                        box=wbox,
                        block_no=int(bno),
                        line_no=int(lno),
                        word_no=int(wno),
                        font_size=sum(sizes) / len(sizes) if sizes else 10.0,
                    )
                )

            # Extract vector lines & drawings for chart/table geometry proposals
            vector_lines: list[dict[str, float]] = []
            for d in page.get_drawings():
                r = d.get("rect")
                if r is not None:
                    nb = frame.display_rect_to_normalized((r.x0, r.y0, r.x1, r.y1))
                    vector_lines.append({"x0": nb.x0, "y0": nb.y0, "x1": nb.x1, "y1": nb.y1})

            image_boxes: list[NormalizedBox] = []
            for img in page.get_images(full=True):
                xref = img[0]
                for rect in page.get_image_rects(xref):
                    image_boxes.append(frame.display_rect_to_normalized((rect.x0, rect.y0, rect.x1, rect.y1)))

            # Detect tables via PyMuPDF find_tables (geometry proposals + cell grids)
            table_proposals: list[NormalizedBox] = []
            raw_tables: list[dict[str, Any]] = []
            try:
                finder = page.find_tables()
                for t in finder.tables:
                    tb = frame.display_rect_to_normalized(tuple(t.bbox))
                    table_proposals.append(tb)
                    extracted = t.extract()
                    raw_tables.append({"bbox": tb.as_list(), "rows": extracted})
                    regions.append(
                        Region(
                            page_id=page_id,
                            kind=RegionKind.TABLE,
                            order_index=order_idx,
                            polygon=tb.to_polygon(),
                            pixel_transform=frame.to_metadata(),
                            raw_text="\n".join(" | ".join(str(c or "") for c in row) for row in extracted),
                            source_task="native_table",
                            geometry_provider="native_pymupdf",
                            metadata={
                                "row_count": len(extracted),
                                "col_count": max((len(r) for r in extracted), default=0),
                            },
                        )
                    )
                    order_idx += 1
            except Exception:
                pass

            # Heuristic chart proposals: image regions or dense clusters of vector rects
            chart_proposals: list[NormalizedBox] = list(image_boxes)
            folio = page.get_label() or self._infer_printed_folio(regions)
            min_font = min(font_sizes) if font_sizes else 0.0
            raw_digest = hashlib.sha256(raw_text_all.encode("utf-8")).hexdigest()
            return NativePageExtraction(
                pdf_index=pdf_index,
                frame=frame,
                folio=folio,
                regions=regions,
                words=words,
                table_proposals=table_proposals,
                chart_proposals=chart_proposals,
                vector_lines=vector_lines,
                image_boxes=image_boxes,
                min_font_size_pt=min_font,
                raw_digest=raw_digest,
                raw_tables=raw_tables,
            )
        finally:
            doc.close()

    @staticmethod
    def _classify_block(text: str, box: NormalizedBox, avg_font: float, max_font: float) -> RegionKind:
        if box.y1 <= 0.11 and len(text) < 120:
            return RegionKind.HEADER
        if box.y0 >= 0.88:
            if _FOOTNOTE_RE.match(text):
                return RegionKind.FOOTNOTE
            return RegionKind.FOOTER
        if _FOOTNOTE_RE.match(text) and box.y0 >= 0.72:
            return RegionKind.FOOTNOTE
        if avg_font >= 16.0 or (max_font > 0 and avg_font >= max_font * 0.92 and len(text) < 120):
            return RegionKind.TITLE if box.y0 < 0.25 else RegionKind.HEADING
        if avg_font >= 12.5 and len(text) < 100 and "\n" not in text:
            return RegionKind.HEADING
        if text.lower().startswith(("figure ", "fig.", "table ", "chart ")):
            return RegionKind.CAPTION
        if text.startswith(("•", "- ", "* ")):
            return RegionKind.LIST_ITEM
        return RegionKind.PARAGRAPH

    @staticmethod
    def _infer_printed_folio(regions: list[Region]) -> str | None:
        for r in regions:
            if r.kind in {RegionKind.FOOTER, RegionKind.HEADER}:
                txt = r.raw_text.strip()
                if _FOOTER_RE.match(txt):
                    m = re.search(r"(\d+)", txt)
                    if m:
                        return m.group(1)
        return None
