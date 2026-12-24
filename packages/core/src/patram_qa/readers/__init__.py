"""Document readers (Patram 1.5, native PyMuPDF, Tesseract OCR), crop planning, and reconciliation."""

from .base import Reader, ReaderRequest, ReaderResponse
from .crop import CropRequest, plan_crops
from .native import NativePageExtraction, NativePyMuPDFReader
from .ocr_baseline import TesseractOCRReader
from .patram import (
    PatramClientConfig,
    PatramReader,
    align_spans_to_words,
    build_patram_messages,
    estimate_image_tokens,
)
from .reconcile import ReconciledValue, reconcile_observations

__all__ = [
    "CropRequest",
    "NativePageExtraction",
    "NativePyMuPDFReader",
    "PatramClientConfig",
    "PatramReader",
    "Reader",
    "ReaderRequest",
    "ReaderResponse",
    "ReconciledValue",
    "TesseractOCRReader",
    "align_spans_to_words",
    "build_patram_messages",
    "estimate_image_tokens",
    "plan_crops",
    "reconcile_observations",
]
