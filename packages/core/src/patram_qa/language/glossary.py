"""Versioned scoped glossary with reviewed surface forms and inflections across 5 Indic scripts + code-mix."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class GlossaryEntry:
    canonical_id: str
    kind: str  # entity, metric, policy
    english: str
    language: str
    surface_forms: tuple[str, ...]
    reviewed_inflections: tuple[str, ...] = ()
    valid_suffixes: tuple[str, ...] = ()
    issuer_scope: str = "*"
    glossary_revision: str = "v1"
    provenance: str = "reviewed_seed"


@dataclass
class ScopedGlossary:
    revision: str = "v1"
    entries: list[GlossaryEntry] = field(default_factory=list)

    def in_scope(self, issuer: str = "*") -> list[GlossaryEntry]:
        return [e for e in self.entries if e.issuer_scope in ("*", issuer)]

    def ambiguous_acronym_targets(self, acronym: str, issuer: str = "*") -> list[GlossaryEntry]:
        needle = acronym.strip().casefold()
        matches = [
            e
            for e in self.in_scope(issuer)
            if e.kind == "policy" and any(s.casefold() == needle for s in e.surface_forms)
        ]
        # Distinct canonical IDs sharing the same acronym signal ambiguity.
        by_id: dict[str, GlossaryEntry] = {}
        for m in matches:
            by_id.setdefault(m.canonical_id, m)
        return list(by_id.values())


def default_glossary() -> ScopedGlossary:
    return ScopedGlossary(
        revision="v1",
        entries=[
            # Entities: Punjab and competing prefix/state distractors
            GlossaryEntry(
                canonical_id="state:Punjab",
                kind="entity",
                english="Punjab",
                language="multi",
                surface_forms=("Punjab", "पंजाब", "পাঞ্জাব", "பஞ்சாப்", "పంజాబ్"),
                reviewed_inflections=(
                    "पंजाब में",
                    "पंजाब का",
                    "पंजाबचा",
                    "पंजाबची",
                    "पंजाबचे",
                    "পাঞ্জাবের",
                    "பஞ்சாபில்",
                    "పంజాబ్‌లో",
                    "పంజాబ్‌లో",
                ),
                valid_suffixes=("में", "का", "की", "के", "चा", "ची", "चे", "ের", "ில்", "‌లో", "లో"),
            ),
            GlossaryEntry(
                canonical_id="state:Punjab Hills",
                kind="entity",
                english="Punjab Hills",
                language="multi",
                surface_forms=("Punjab Hills", "पंजाब हिल्स"),
            ),
            GlossaryEntry(
                canonical_id="state:Kerala",
                kind="entity",
                english="Kerala",
                language="multi",
                surface_forms=("Kerala", "केरल", "কেরালা", "கேரளா", "కేరళ"),
                reviewed_inflections=("केरल का", "केरल में", "केरळचा", "কেরালার", "கேரளாவில்", "కేరళలో"),
            ),
            GlossaryEntry(
                canonical_id="state:Gujarat",
                kind="entity",
                english="Gujarat",
                language="multi",
                surface_forms=("Gujarat", "गुजरात", "গুজরাট", "குஜராத்", "గుజరాత్"),
                reviewed_inflections=("गुजरात का", "गुजरात में", "गुजरातचा", "গুজরাটের", "குஜராத்தில்", "గుజరాత్‌లో"),
            ),
            GlossaryEntry(
                canonical_id="state:Maharashtra",
                kind="entity",
                english="Maharashtra",
                language="multi",
                surface_forms=("Maharashtra", "महाराष्ट्र", "মহারাষ্ট্র", "மகாராஷ்டிரா", "మహారాష్ట్ర"),
            ),
            # Metrics
            GlossaryEntry(
                canonical_id="metric:revenue",
                kind="metric",
                english="revenue",
                language="multi",
                surface_forms=(
                    "revenue",
                    "राजस्व",
                    "महसूल",
                    "রাজস্ব",
                    "வருவாய்",
                    "ఆదాయం",
                    "varuvai",
                    "aadayam",
                    "rajswa",
                ),
            ),
            GlossaryEntry(
                canonical_id="metric:orders",
                kind="metric",
                english="orders",
                language="multi",
                surface_forms=("orders", "ऑर्डर", "অর্ডার", "ஆர்டர்கள்", "ఆర్డర్లు"),
            ),
            GlossaryEntry(
                canonical_id="metric:profit",
                kind="metric",
                english="profit",
                language="multi",
                surface_forms=("profit", "लाभ", "नफा", "লাভ", "லாபம்", "లాభం"),
            ),
            # Policy acronym example for C11
            GlossaryEntry(
                canonical_id="policy:POL-101",
                kind="policy",
                english="National Export Credit Scheme",
                language="multi",
                surface_forms=("POL-101", "NECS", "National Export Credit Scheme"),
            ),
        ],
    )
