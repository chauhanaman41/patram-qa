"""PDF page rasterization and high-DPI region crop rendering with tile safety caps."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

import fitz

from patram_qa.contracts.common import NormalizedBox

from .coordinates import PageFrame


@dataclass(frozen=True)
class RenderedPage:
    pdf_index: int
    png_bytes: bytes
    sha256: str
    frame: PageFrame
    folio_label: str | None
    is_blank: bool
    tiles: list[tuple[NormalizedBox, bytes]]


@dataclass(frozen=True)
class RenderedCrop:
    pdf_index: int
    dpi: float
    png_bytes: bytes
    sha256: str
    crop_window: NormalizedBox
    pixel_width: int
    pixel_height: int
    page_width_px: int
    page_height_px: int


def _is_mostly_blank(pix: fitz.Pixmap) -> bool:
    if pix.width == 0 or pix.height == 0:
        return True
    samples = pix.samples
    step = max(1, len(samples) // 3000)
    sampled = samples[::step]
    if not sampled:
        return True
    return min(sampled) > 248


def render_page(
    pdf_bytes: bytes,
    pdf_index: int,
    *,
    dpi: int = 120,
    max_tile_pixels: int = 40_000_000,
) -> RenderedPage:
    """Render a physical PDF page at target DPI with canonical CropBox transform metadata."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        page = doc.load_page(pdf_index)
        frame = PageFrame.from_fitz_page(page, dpi=float(dpi))
        scale = dpi / 72.0
        total_pixels = frame.pixel_width * frame.pixel_height
        tiles: list[tuple[NormalizedBox, bytes]] = []

        # Cap overview raster if page exceeds tile limit, while emitting overlapping tiles.
        if total_pixels > max_tile_pixels:
            safe_scale = scale * (max_tile_pixels / total_pixels) ** 0.5
            mat = fitz.Matrix(safe_scale, safe_scale)
            pix = page.get_pixmap(matrix=mat, colorspace=fitz.csRGB, alpha=False)
            frame = PageFrame.from_fitz_page(page, dpi=safe_scale * 72.0)
            # Emit 2x2 overlapping tiles at requested resolution
            rect = page.rect
            for r in range(2):
                for c in range(2):
                    overlap = 0.05
                    nx0 = max(0.0, c * 0.5 - (overlap if c > 0 else 0.0))
                    ny0 = max(0.0, r * 0.5 - (overlap if r > 0 else 0.0))
                    nx1 = min(1.0, (c + 1) * 0.5 + (overlap if c < 1 else 0.0))
                    ny1 = min(1.0, (r + 1) * 0.5 + (overlap if r < 1 else 0.0))
                    clip = fitz.Rect(nx0 * rect.width, ny0 * rect.height, nx1 * rect.width, ny1 * rect.height)
                    tpix = page.get_pixmap(
                        matrix=fitz.Matrix(scale, scale), clip=clip, colorspace=fitz.csRGB, alpha=False
                    )
                    tiles.append((NormalizedBox(x0=nx0, y0=ny0, x1=nx1, y1=ny1), tpix.tobytes("png")))
        else:
            mat = fitz.Matrix(scale, scale)
            pix = page.get_pixmap(matrix=mat, colorspace=fitz.csRGB, alpha=False)

        png_bytes = pix.tobytes("png")
        label = page.get_label() or None
        is_blank = (not page.get_text("text").strip()) and _is_mostly_blank(pix)
        return RenderedPage(
            pdf_index=pdf_index,
            png_bytes=png_bytes,
            sha256=hashlib.sha256(png_bytes).hexdigest(),
            frame=frame,
            folio_label=label,
            is_blank=is_blank,
            tiles=tiles,
        )
    finally:
        doc.close()


def render_crop(
    pdf_bytes: bytes,
    pdf_index: int,
    box: NormalizedBox,
    *,
    dpi: int = 300,
    pad_pt: float = 24.0,
) -> RenderedCrop:
    """Render a padded high-DPI crop clipped to the visible CropBox with exact back-transform window."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        page = doc.load_page(pdf_index)
        rect = page.rect
        x0 = max(0.0, box.x0 * rect.width - pad_pt)
        y0 = max(0.0, box.y0 * rect.height - pad_pt)
        x1 = min(rect.width, box.x1 * rect.width + pad_pt)
        y1 = min(rect.height, box.y1 * rect.height + pad_pt)
        clip = fitz.Rect(x0, y0, max(x0 + 1.0, x1), max(y0 + 1.0, y1))
        scale = dpi / 72.0
        pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), clip=clip, colorspace=fitz.csRGB, alpha=False)
        png = pix.tobytes("png")
        crop_window = NormalizedBox(
            x0=max(0.0, min(1.0, clip.x0 / rect.width)),
            y0=max(0.0, min(1.0, clip.y0 / rect.height)),
            x1=max(0.0, min(1.0, clip.x1 / rect.width)),
            y1=max(0.0, min(1.0, clip.y1 / rect.height)),
        )
        return RenderedCrop(
            pdf_index=pdf_index,
            dpi=float(dpi),
            png_bytes=png,
            sha256=hashlib.sha256(png).hexdigest(),
            crop_window=crop_window,
            pixel_width=pix.width,
            pixel_height=pix.height,
            page_width_px=int(round(rect.width * scale)),
            page_height_px=int(round(rect.height * scale)),
        )
    finally:
        doc.close()
