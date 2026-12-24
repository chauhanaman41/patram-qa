"""Generate static real-evidence web assets, docs bundle, eval snapshot, and pre-recorded demo traces."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "packages" / "core" / "src"))
sys.path.insert(0, str(REPO_ROOT))

from apps.api.dependencies import build_container  # noqa: E402
from apps.api.routes.docs import _ALLOWLIST  # noqa: E402

from patram_qa.contracts.common import NormalizedBox  # noqa: E402
from patram_qa.ingest.render import render_crop, render_page  # noqa: E402

PUBLIC_ASSETS = REPO_ROOT / "apps" / "web" / "public" / "assets"
WEB_DATA = REPO_ROOT / "apps" / "web" / "src" / "data"
DEMO_PDF = REPO_ROOT / "var" / "datasets" / "demo" / "Annual_Report_Demo.pdf"


def _write_cross_lingual_svg() -> None:
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 190" role="img" aria-label="Cross-lingual grounding pipeline">
  <defs>
    <linearGradient id="accentGlow" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#f2551d" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#f2551d" stop-opacity="0.06"/>
    </linearGradient>
    <marker id="arr" markerWidth="10" markerHeight="10" refX="7" refY="5" orient="auto">
      <path d="M0,1 L8,5 L0,9 z" fill="#f2551d"/>
    </marker>
  </defs>
  <rect x="0" y="0" width="920" height="190" rx="18" fill="#0f1115" stroke="#24272d"/>
  <g font-family="Inter, system-ui, sans-serif">
    <rect x="28" y="50" width="180" height="90" rx="14" fill="#181b21" stroke="#313640"/>
    <text x="118" y="84" fill="#f3f4f6" font-size="14" font-weight="700" text-anchor="middle">Indic / Code-Mixed</text>
    <text x="118" y="106" fill="#9ca3af" font-size="11.5" text-anchor="middle">Hindi · Hinglish · Scripts</text>
    <text x="118" y="124" fill="#f2551d" font-size="10.5" font-family="JetBrains Mono, monospace" text-anchor="middle">Query Input</text>

    <line x1="208" y1="95" x2="252" y2="95" stroke="#f2551d" stroke-width="2" marker-end="url(#arr)"/>

    <rect x="258" y="50" width="180" height="90" rx="14" fill="#181b21" stroke="#313640"/>
    <text x="348" y="84" fill="#f3f4f6" font-size="14" font-weight="700" text-anchor="middle">Protected Pivot</text>
    <text x="348" y="106" fill="#9ca3af" font-size="11.5" text-anchor="middle">FY2025 · Codes · Units</text>
    <text x="348" y="124" fill="#10b981" font-size="10.5" font-family="JetBrains Mono, monospace" text-anchor="middle">Slot-Safe Masking</text>

    <line x1="438" y1="95" x2="482" y2="95" stroke="#f2551d" stroke-width="2" marker-end="url(#arr)"/>

    <rect x="488" y="44" width="192" height="102" rx="14" fill="url(#accentGlow)" stroke="#f2551d" stroke-width="1.5"/>
    <text x="584" y="82" fill="#f9fafb" font-size="14" font-weight="700" text-anchor="middle">English Evidence Gate</text>
    <text x="584" y="104" fill="#d1d5db" font-size="11.5" text-anchor="middle">Hard entity/period check</text>
    <text x="584" y="124" fill="#f2551d" font-size="10.5" font-family="JetBrains Mono, monospace" text-anchor="middle">Verified or "not found"</text>

    <line x1="680" y1="95" x2="724" y2="95" stroke="#f2551d" stroke-width="2" marker-end="url(#arr)"/>

    <rect x="730" y="50" width="162" height="90" rx="14" fill="#181b21" stroke="#313640"/>
    <text x="811" y="84" fill="#f3f4f6" font-size="14" font-weight="700" text-anchor="middle">Cited Answer</text>
    <text x="811" y="106" fill="#9ca3af" font-size="11.5" text-anchor="middle">[p. X] BBox + Crop</text>
    <text x="811" y="124" fill="#9ca3af" font-size="10.5" font-family="JetBrains Mono, monospace" text-anchor="middle">Zero Fabrication</text>
  </g>
</svg>
"""
    (PUBLIC_ASSETS / "diagram-cross-lingual.svg").write_text(svg, encoding="utf-8")


def _export_demo_traces_and_images() -> None:
    pdf_bytes = DEMO_PDF.read_bytes()
    p2 = render_page(pdf_bytes, 1, dpi=120)
    p3 = render_page(pdf_bytes, 2, dpi=120)
    (PUBLIC_ASSETS / "demo-page-2.png").write_bytes(p2.png_bytes)
    (PUBLIC_ASSETS / "demo-page-3.png").write_bytes(p3.png_bytes)

    with TemporaryDirectory() as tmp:
        c = build_container(
            profile="local",
            db_path=str(Path(tmp) / "demo.db"),
            objects_dir=str(Path(tmp) / "objs"),
        )
        c.settings.inference.reader = "native"
        try:
            col = c.service.create_collection("Annual Report Demo")
            c.service.ingest_pdf(col.id, pdf_bytes, "Annual_Report_Demo.pdf", title="Annual Report Demo")
            queries = [
                ("lookup-en", "EN · Table Lookup", "en", "What was Punjab revenue in FY2025?"),
                (
                    "delta-hinglish",
                    "Hinglish · 2-Page Delta",
                    "hi-Latn",
                    "Punjab ka revenue FY2024 se FY2025 tak kitna badha?",
                ),
                ("absent-nearmiss", "EN · Absent Near-Miss", "en", "What was Gujarat revenue in FY2025?"),
            ]
            traces = []
            crop_saved = False
            for key, label, lang, q in queries:
                ans = c.service.answer_question(col.id, q)
                payload = ans.to_public_payload()
                if not crop_saved and payload.get("citations"):
                    c0 = payload["citations"][0]
                    box = NormalizedBox.from_list(c0["box"])
                    crop = render_crop(pdf_bytes, int(c0["page"]) - 1, box, dpi=300)
                    (PUBLIC_ASSETS / "demo-table-crop.png").write_bytes(crop.png_bytes)
                    crop_saved = True
                # Rewrite local image URLs for static offline demo replay
                for cit in payload.get("citations", []):
                    cit["static_page_img"] = f"/assets/demo-page-{cit['page']}.png"
                    cit["static_crop_img"] = "/assets/demo-table-crop.png"
                traces.append(
                    {
                        "id": key,
                        "label": label,
                        "locale": lang,
                        "question": q,
                        "source": "Pre-recorded local run on Annual_Report_Demo.pdf (native PyMuPDF reader)",
                        "answer": payload,
                    }
                )
            if not crop_saved:
                crop = render_crop(pdf_bytes, 2, NormalizedBox(x0=0.1, y0=0.14, x1=0.72, y1=0.28), dpi=300)
                (PUBLIC_ASSETS / "demo-table-crop.png").write_bytes(crop.png_bytes)
            (WEB_DATA / "demoTraces.json").write_text(
                json.dumps(traces, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
        finally:
            c.repo.close()


def _export_static_docs() -> None:
    docs_root = (REPO_ROOT / "docs").resolve()
    items = []
    for slug, title, group, rel in _ALLOWLIST:
        p = (docs_root / rel).resolve()
        if p.is_file():
            items.append(
                {
                    "slug": slug,
                    "title": title,
                    "group": group,
                    "content": p.read_text(encoding="utf-8"),
                }
            )
    (WEB_DATA / "staticDocs.json").write_text(
        json.dumps({"docs": items}, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def _export_static_eval() -> None:
    from evaluation.summary import summary

    def load_opt(path: Path) -> object | None:
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
        return None

    measurements = load_opt(REPO_ROOT / "artifacts" / "public" / "submission" / "measurements.json")
    runs = []
    for name in ("docker-stack.json", "ocr.json", "smoke-nf4.json"):
        data = load_opt(REPO_ROOT / "var" / "runs" / name)
        if data is not None:
            runs.append({"id": name.removesuffix(".json"), "filename": name, "summary": data})
    payload = {
        "measurements": measurements,
        "experiments": summary(REPO_ROOT / "var" / "runs"),
        "runs": runs,
        "has_blind_qa_scores": False,
        "source_mode": "static_snapshot",
        "note": "Statically bundled snapshot of real local run artifacts. Official blind QA scores remain outstanding.",
    }
    (WEB_DATA / "staticEval.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def main() -> None:
    PUBLIC_ASSETS.mkdir(parents=True, exist_ok=True)
    WEB_DATA.mkdir(parents=True, exist_ok=True)
    _write_cross_lingual_svg()
    _export_demo_traces_and_images()
    _export_static_docs()
    _export_static_eval()
    print("Generated web assets, real demo traces, staticDocs.json, and staticEval.json")


if __name__ == "__main__":
    main()
