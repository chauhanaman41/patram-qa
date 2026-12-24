"""Evaluate ruled-grid recovery on image-only PDF pages. No PDF text layer is read for OCR."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import pymupdf
from apps.api.dependencies import build_container
from scripts.seed_public_demo import seed_demo

from patram_qa.ingest.render import render_page
from patram_qa.readers.base import Reader, ReaderRequest, ReaderResponse
from patram_qa.readers.ocr_baseline import TesseractOCRReader
from patram_qa.readers.scan import scan_regions


class TraceReader:
    """Keep actual crop outputs for a reproducible disagreement audit."""

    def __init__(self, reader: Reader):
        self.reader = reader
        self.model_id = reader.model_id
        self.model_revision = reader.model_revision
        self.reads: list[str] = []

    def read(self, request: ReaderRequest) -> ReaderResponse:
        response = self.reader.read(request)
        if request.task == "read_value":
            self.reads.append(response.raw_text)
        return response


def scans(root):
    path = seed_demo(root)
    with pymupdf.open(path) as doc:
        page = doc.new_page(width=680, height=510)
        page.insert_text((132, 70), "Revenue (INR crore)", fontsize=16)
        for y in (175, 216, 257, 298):
            page.draw_line((115, y), (596, y))
        for x in (115, 295, 596):
            page.draw_line((x, 175), (x, 298))
        for i, row in enumerate([("State", "Revenue FY2026"), ("Punjab", "73"), ("Kerala", "91")]):
            for x, word in zip((127, 307), row):
                page.insert_text((x, 202 + i * 41), word, fontsize=13)
        page.insert_text((120, 421), "2. Provisional figures", fontsize=10)
        with pymupdf.open() as dest:
            for pg in list(doc)[1:]:
                page = dest.new_page(width=pg.rect.width, height=pg.rect.height)
                page.insert_image(page.rect, stream=pg.get_pixmap(dpi=300).tobytes("png"))
                assert not page.get_text().strip()
            return dest.tobytes()


def main():
    profile = os.environ.get("PATRAM_READER", "native")
    with TemporaryDirectory(dir="var") as tmp:
        root = Path(tmp)
        data = scans(root)
        baseline = TesseractOCRReader()
        readings = []
        for i, expected in enumerate(
            [[["Punjab", "42"]], [["Punjab", "58"]], [["Punjab", "73"], ["Kerala", "91"]]]
        ):
            png = render_page(data, i, dpi=300).png_bytes
            raw = baseline.read(ReaderRequest("transcribe", [str(i + 1)], [png])).raw_text
            regions = scan_regions(png, uuid4())
            table = next((r.raw_text for r in regions if r.kind.value == "table"), "")
            readings.append(
                dict(
                    page=i + 1,
                    raw=raw,
                    table=table,
                    context=[r.raw_text for r in regions if r.kind.value != "table"],
                    baseline_tokens=all(t in raw.split() for pair in expected for t in pair),
                    bound_rows=all(" | ".join(row) in table.splitlines() for row in expected),
                )
            )
        path = Path("var/runs") / f"scans-{profile}.json"
        out = dict(reader=profile, scope="three generated image-only pages", pages=readings, checks=[])
        path.write_text(json.dumps(out, indent=2))
        c = build_container(db_path=str(root / "scans.db"), objects_dir=str(root / "objects"))
        try:
            if c.service.patram_reader:
                trace = TraceReader(c.service.patram_reader)
                c.service.patram_reader = trace
                out["verification_reads"] = trace.reads
            col = c.service.create_collection("Scanned report")
            ingestion = c.service.ingest_pdf(col.id, data, "scans.pdf", require_patram=profile != "native")
            out["warnings"] = ingestion.warnings
            for entity, year, expected, index in [
                ("Punjab", 2024, "42", 1),
                ("Punjab", 2025, "58", 2),
                ("Kerala", 2026, "91", 3),
                ("Gujarat", 2026, "not found", None),
            ]:
                q = f"What was {entity} revenue in FY{year}?"
                a = c.service.answer_question(col.id, q)
                ok = (
                    a.to_public_payload() == {"answer": "not found", "citations": []}
                    if index is None
                    else bool(
                        a.claims
                        and a.claims[0].value == expected
                        and any(cit.page == index for cit in a.citations)
                    )
                )
                out["checks"].append(dict(question=q, answer=a.answer, expected=expected, passed=ok))
                path.write_text(json.dumps(out, indent=2))
                print(q, a.answer, ok, flush=True)
        finally:
            c.repo.close()
        if not all(r["passed"] for r in out["checks"]):
            raise RuntimeError("Scan regression")


if __name__ == "__main__":
    main()
