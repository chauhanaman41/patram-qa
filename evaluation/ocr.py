"""Paired text-layer versus Tesseract transcription of synthetic fixture pages."""

import json
import re
from pathlib import Path

import pymupdf

from patram_qa.ingest.render import render_page
from patram_qa.readers.base import ReaderRequest
from patram_qa.readers.ocr_baseline import TesseractOCRReader


def measure(source: Path) -> dict[str, object]:
    data = source.read_bytes()
    reader = TesseractOCRReader()
    rows = []
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        for index, year, amount in [(1, "FY2024", "42"), (2, "FY2025", "58")]:
            img = render_page(data, index, dpi=300)
            ocr = reader.read(ReaderRequest("transcribe", [str(index + 1)], [img.png_bytes]))
            for method, content in [("text", pdf[index].get_text()), ("tesseract", ocr.raw_text)]:
                tokens = re.findall(r"[a-z0-9]+", content.casefold())
                expected = ["punjab", year.lower(), amount, "inr", "crore", "excludes", "returns"]
                rows.append(
                    dict(
                        page=index + 1,
                        method=method,
                        observed=content,
                        missing=[x for x in expected if x not in tokens],
                    )
                )
    return {
        "fixture": "Annual_Report_Demo.pdf",
        "metric": "token presence, not row binding",
        "readings": rows,
    }


if __name__ == "__main__":
    result = measure(Path("var/datasets/demo/Annual_Report_Demo.pdf"))
    Path("var/runs").mkdir(parents=True, exist_ok=True)
    Path("var/runs/ocr.json").write_text(json.dumps(result, indent=2))
    print(result)
