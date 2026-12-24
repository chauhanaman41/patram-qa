"""PDF ingestion, canonical CropBox coordinates, rasterization, layout, and reading order."""

from .coordinates import (
    PageFrame,
    crop_point_to_page,
    normalize_box_to_pixels,
    pixels_to_normalized_box,
    transform_crop_box_to_page,
)
from .digest import sha256_bytes, sha256_file
from .layout import LayoutResult, build_layout, merge_proposals, segment_bands_and_columns
from .reading_order import (
    detect_repeated_furniture,
    link_captions,
    link_footnotes,
    order_blocks,
    reversible_dehyphenate,
)
from .render import RenderedCrop, RenderedPage, render_crop, render_page
from .validate import PDFValidationResult, validate_pdf_bytes

__all__ = [
    "LayoutResult",
    "PDFValidationResult",
    "PageFrame",
    "RenderedCrop",
    "RenderedPage",
    "build_layout",
    "crop_point_to_page",
    "detect_repeated_furniture",
    "link_captions",
    "link_footnotes",
    "merge_proposals",
    "normalize_box_to_pixels",
    "order_blocks",
    "pixels_to_normalized_box",
    "render_crop",
    "render_page",
    "reversible_dehyphenate",
    "segment_bands_and_columns",
    "sha256_bytes",
    "sha256_file",
    "transform_crop_box_to_page",
    "validate_pdf_bytes",
]
