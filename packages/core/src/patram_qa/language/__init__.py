"""Indian-language normalization, detection, placeholder protection, morphology, transliteration, translation."""

from .detect import detect_language, detect_span_languages
from .glossary import GlossaryEntry, ScopedGlossary, default_glossary
from .morphology import MorphologyResult, resolve_surface_and_inflection
from .normalize import INDIC_DIGIT_TRANS, NormalizedText, normalize_query, strip_zero_width
from .protect import (
    ProtectedText,
    extract_exact_codes,
    protect_slots,
    restore_slots,
    validate_translation_integrity,
)
from .translate import GlossaryPivotTranslator, IndicTrans2Translator, TranslationResult
from .transliterate import transliterate_uncertain_spans

__all__ = [
    "GlossaryEntry",
    "GlossaryPivotTranslator",
    "INDIC_DIGIT_TRANS",
    "IndicTrans2Translator",
    "MorphologyResult",
    "NormalizedText",
    "ProtectedText",
    "ScopedGlossary",
    "TranslationResult",
    "default_glossary",
    "detect_language",
    "detect_span_languages",
    "extract_exact_codes",
    "normalize_query",
    "protect_slots",
    "resolve_surface_and_inflection",
    "restore_slots",
    "strip_zero_width",
    "transliterate_uncertain_spans",
    "validate_translation_integrity",
]
