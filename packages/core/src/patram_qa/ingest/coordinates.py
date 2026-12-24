"""Canonical CropBox coordinate frame (top-left origin, normalized [0,1]) and round-trip transforms."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import fitz

from patram_qa.contracts.common import NormalizedBox


def _clamp01(v: float) -> float:
    return max(0.0, min(1.0, float(v)))


@dataclass(frozen=True)
class PageFrame:
    """Bijection between PDF page coordinates, displayed rotated CropBox points, and raster pixels."""

    pdf_index: int
    cropbox: tuple[float, float, float, float]
    mediabox: tuple[float, float, float, float]
    rotation: int
    display_width_pt: float
    display_height_pt: float
    dpi: float
    pixel_width: int
    pixel_height: int
    clip_offset_x_px: float = 0.0
    clip_offset_y_px: float = 0.0
    pad_left_px: float = 0.0
    pad_top_px: float = 0.0
    pad_right_px: float = 0.0
    pad_bottom_px: float = 0.0
    pdf_to_display: tuple[float, float, float, float, float, float] = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)

    @classmethod
    def from_fitz_page(cls, page: fitz.Page, dpi: float) -> PageFrame:
        cb = page.cropbox
        mb = page.mediabox
        rot = int(page.rotation) % 360
        scale = dpi / 72.0
        rot_mat = page.rotation_matrix
        rect = page.rect  # visible CropBox after rotation, top-left (0,0) in PyMuPDF display space
        px_w = max(1, int(round(rect.width * scale)))
        px_h = max(1, int(round(rect.height * scale)))
        mat = rot_mat * fitz.Matrix(scale, scale)
        return cls(
            pdf_index=page.number,
            cropbox=(float(cb.x0), float(cb.y0), float(cb.x1), float(cb.y1)),
            mediabox=(float(mb.x0), float(mb.y0), float(mb.x1), float(mb.y1)),
            rotation=rot,
            display_width_pt=float(rect.width),
            display_height_pt=float(rect.height),
            dpi=float(dpi),
            pixel_width=px_w,
            pixel_height=px_h,
            pdf_to_display=(
                float(mat.a),
                float(mat.b),
                float(mat.c),
                float(mat.d),
                float(mat.e),
                float(mat.f),
            ),
        )

    def to_metadata(self) -> dict[str, Any]:
        return {
            "pdf_index": self.pdf_index,
            "cropbox": list(self.cropbox),
            "mediabox": list(self.mediabox),
            "rotation": self.rotation,
            "display_width_pt": self.display_width_pt,
            "display_height_pt": self.display_height_pt,
            "dpi": self.dpi,
            "pixel_width": self.pixel_width,
            "pixel_height": self.pixel_height,
            "clip_offset_px": [self.clip_offset_x_px, self.clip_offset_y_px],
            "padding_px": [self.pad_left_px, self.pad_top_px, self.pad_right_px, self.pad_bottom_px],
            "pdf_to_display_matrix": list(self.pdf_to_display),
        }

    def pdf_rect_to_normalized(self, rect: tuple[float, float, float, float]) -> NormalizedBox:
        """Convert unrotated PyMuPDF page rect (already relative to visible unrotated CropBox origin) to canonical [0,1]."""
        x0, y0, x1, y1 = rect
        mat = fitz.Matrix(*self.pdf_to_display)
        corners = [
            fitz.Point(x0, y0) * mat,
            fitz.Point(x1, y0) * mat,
            fitz.Point(x1, y1) * mat,
            fitz.Point(x0, y1) * mat,
        ]
        # `pdf_to_display` already scales to pixel space; map back to unpadded displayed fractions.
        xs = [(p.x - self.clip_offset_x_px) / self.pixel_width for p in corners]
        ys = [(p.y - self.clip_offset_y_px) / self.pixel_height for p in corners]
        return NormalizedBox(
            x0=_clamp01(min(xs)),
            y0=_clamp01(min(ys)),
            x1=_clamp01(max(xs)),
            y1=_clamp01(max(ys)),
        )

    def display_rect_to_normalized(self, rect: tuple[float, float, float, float]) -> NormalizedBox:
        """Convert already-rotated display-space rect (points, top-left origin) to canonical [0,1]."""
        x0, y0, x1, y1 = rect
        return NormalizedBox(
            x0=_clamp01(min(x0, x1) / self.display_width_pt),
            y0=_clamp01(min(y0, y1) / self.display_height_pt),
            x1=_clamp01(max(x0, x1) / self.display_width_pt),
            y1=_clamp01(max(y0, y1) / self.display_height_pt),
        )


def pixels_to_normalized_box(
    px_box: tuple[float, float, float, float],
    page_width_px: int,
    page_height_px: int,
    *,
    pad_left: float = 0.0,
    pad_top: float = 0.0,
    pad_right: float = 0.0,
    pad_bottom: float = 0.0,
) -> NormalizedBox:
    """Remove letterboxing padding first, then map pixel box into canonical [0,1] frame."""
    inner_w = max(1.0, float(page_width_px) - pad_left - pad_right)
    inner_h = max(1.0, float(page_height_px) - pad_top - pad_bottom)
    x0, y0, x1, y1 = px_box
    return NormalizedBox(
        x0=_clamp01((min(x0, x1) - pad_left) / inner_w),
        y0=_clamp01((min(y0, y1) - pad_top) / inner_h),
        x1=_clamp01((max(x0, x1) - pad_left) / inner_w),
        y1=_clamp01((max(y0, y1) - pad_top) / inner_h),
    )


def normalize_box_to_pixels(
    box: NormalizedBox,
    page_width_px: int,
    page_height_px: int,
    *,
    outward_round: bool = False,
) -> tuple[int, int, int, int]:
    """Convert canonical [0,1] box to pixel coordinates; round outward only for final highlights."""
    import math

    x0 = box.x0 * page_width_px
    y0 = box.y0 * page_height_px
    x1 = box.x1 * page_width_px
    y1 = box.y1 * page_height_px
    if outward_round:
        return (
            max(0, math.floor(x0)),
            max(0, math.floor(y0)),
            min(page_width_px, math.ceil(x1)),
            min(page_height_px, math.ceil(y1)),
        )
    return (int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1)))


def crop_point_to_page(
    u: float,
    v: float,
    *,
    left_px: float,
    top_px: float,
    crop_width_px: float,
    crop_height_px: float,
    page_width_px: float,
    page_height_px: float,
    pad_left_px: float = 0.0,
    pad_top_px: float = 0.0,
    pad_right_px: float = 0.0,
    pad_bottom_px: float = 0.0,
) -> tuple[float, float]:
    """Exact guide-04 mapping from crop-local (u,v) after removing letterboxing to full-page canonical frame."""
    unpad_w = max(1.0, crop_width_px - pad_left_px - pad_right_px)
    unpad_h = max(1.0, crop_height_px - pad_top_px - pad_bottom_px)
    local_u = (u * crop_width_px - pad_left_px) / unpad_w
    local_v = (v * crop_height_px - pad_top_px) / unpad_h
    px = (left_px + local_u * unpad_w) / page_width_px
    py = (top_px + local_v * unpad_h) / page_height_px
    return (_clamp01(px), _clamp01(py))


def transform_crop_box_to_page(
    crop_box: NormalizedBox,
    crop_window_on_page: NormalizedBox,
) -> NormalizedBox:
    """Map an unpadded crop-local box [0,1] into the enclosing full-page canonical frame [0,1]."""
    cw = crop_window_on_page.x1 - crop_window_on_page.x0
    ch = crop_window_on_page.y1 - crop_window_on_page.y0
    return NormalizedBox(
        x0=_clamp01(crop_window_on_page.x0 + crop_box.x0 * cw),
        y0=_clamp01(crop_window_on_page.y0 + crop_box.y0 * ch),
        x1=_clamp01(crop_window_on_page.x0 + crop_box.x1 * cw),
        y1=_clamp01(crop_window_on_page.y0 + crop_box.y1 * ch),
    )
