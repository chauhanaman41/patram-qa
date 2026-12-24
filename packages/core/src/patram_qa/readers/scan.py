"""Conservative geometry recovery for a single rectangular ruled table in a scan."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from uuid import UUID

import numpy as np
from PIL import Image, ImageOps

from patram_qa.contracts.common import NormalizedBox
from patram_qa.contracts.evidence import Region, RegionKind


def bands(mask: np.ndarray) -> list[int]:
    loc = np.flatnonzero(mask)
    if not len(loc):
        return []
    return [int(np.median(run)) for run in np.split(loc, np.flatnonzero(np.diff(loc) > 1) + 1)]


def grid(ink: np.ndarray) -> tuple[list[int], list[int]] | None:
    h, w = ink.shape
    ys = bands(ink.sum(axis=1) > w * 0.26)
    if not 3 <= len(ys) <= 101 or min(np.diff(ys)) < 16:
        return None
    xs = bands(ink[ys[0] : ys[-1]].mean(axis=0) > 0.95)
    if not 3 <= len(xs) <= 21 or min(np.diff(xs)) < 24:
        return None
    if any(ink[y, xs[0] : xs[-1]].mean() < 0.95 for y in ys):
        return None
    return xs, ys


def scan_regions(png: bytes, page_id: UUID, data_dir: Path = Path("var/models")) -> list[Region]:
    try:
        import tesserocr
    except ImportError:
        return []
    if not (data_dir / "eng.traineddata").is_file():
        return []
    image = Image.open(BytesIO(png)).convert("L")
    w, h = image.size
    detected = grid(np.asarray(image) < 150)
    if not detected:
        return []
    xs, ys = detected
    result: list[Region] = []

    def box(a: int, b: int, c: int, d: int) -> NormalizedBox:
        return NormalizedBox(x0=a / w, y0=b / h, x1=c / w, y1=d / h)

    with tesserocr.PyTessBaseAPI(path=str(data_dir.resolve()), lang="eng") as api:

        def read(rect: tuple[int, int, int, int], psm: int) -> str:
            api.SetPageSegMode(psm)
            api.SetImage(ImageOps.expand(image.crop(rect), border=12, fill=255))
            return api.GetUTF8Text().strip()

        rows = []
        boxes = []
        for y0, y1 in zip(ys, ys[1:]):
            row = []
            positions = []
            for x0, x1 in zip(xs, xs[1:]):
                pad = min(7, (y1 - y0) // 6, (x1 - x0) // 6)
                text = read((x0 + pad, y0 + pad, x1 - pad, y1 - pad), tesserocr.PSM.SINGLE_LINE)
                if not text or "|" in text or "\n" in text:
                    return []
                row.append(text)
                # Bound ink inside this cell. Page-level padding can leak a neighboring value into a crop.
                left, top, right, bottom = x0 + pad, y0 + pad, x1 - pad, y1 - pad
                bounds = (
                    image.crop((left, top, right, bottom)).point(lambda v: 255 if v < 170 else 0).getbbox()
                )
                if bounds is None:
                    return []
                a, b, c, d = bounds
                margin = max(8, (d - b) // 2)
                positions.append(
                    box(
                        left + max(0, a - margin),
                        top + max(0, b - margin),
                        min(right, left + c + margin),
                        min(bottom, top + d + margin),
                    ).as_list()
                )
            rows.append(row)
            boxes.append(positions)
        for kind, rect in [
            (RegionKind.TITLE, (0, 0, w, ys[0] - 7)),
            (RegionKind.TABLE, (xs[0], ys[0], xs[-1], ys[-1])),
            (RegionKind.NOTE, (0, ys[-1] + 7, w, h)),
        ]:
            if rect[3] <= rect[1]:
                continue
            if kind == RegionKind.TABLE:
                content = "\n".join(" | ".join(row) for row in rows)
            else:
                content = read(rect, tesserocr.PSM.AUTO)
                if not content:
                    continue
            result.append(
                Region(
                    page_id=page_id,
                    kind=kind,
                    order_index=len(result),
                    polygon=box(*rect).to_polygon(),
                    raw_text=content,
                    source_task="scan_grid",
                    geometry_provider="tesseract_grid",
                    metadata={"cell_boxes": boxes} if kind == RegionKind.TABLE else {},
                )
            )
    return result
