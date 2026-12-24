"""Exercise ingestion and the complete query path against independently selected reader profiles."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from apps.api.dependencies import build_container
from scripts.seed_public_demo import seed_demo


def main() -> None:
    import os

    parser = argparse.ArgumentParser()
    parser.add_argument("--reader", choices=["native", "local", "http"], default="local")
    parser.add_argument("--precision", choices=["bf16", "nf4"], default="nf4")
    args = parser.parse_args()
    os.environ["PATRAM_READER"] = args.reader
    os.environ["PATRAM_PRECISION"] = args.precision
    suffix = "-adapter" if os.getenv("ADAPTER_PATH") else ""
    if os.getenv("PATRAM_NEURAL_SEARCH") == "1":
        suffix += "-bge-bf16" if os.getenv("PATRAM_SEARCH_BF16") == "1" else "-bge"
    out = Path("var/runs") / f"check-{args.reader}-{args.precision}{suffix}.json"
    out.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir="var") as tmp:
        root = Path(tmp)
        app = build_container(db_path=str(root / "test.db"), objects_dir=str(root / "objects"))
        svc = app.service
        pdf = seed_demo(root)
        col = svc.create_collection("QA check")
        try:
            ingest = svc.ingest_pdf(
                col.id, pdf.read_bytes(), pdf.name, require_patram=args.reader != "native"
            )
            print(ingest.claim_count, "claims", flush=True)
            rows = []
            for question, expected in [
                ("What was Punjab revenue in FY2025?", "58"),
                ("Punjab ka revenue FY2024 se FY2025 tak kitna badha?", "16"),
                ("What was Gujarat revenue in FY2025?", "not found"),
            ]:
                answer = svc.answer_question(col.id, question)
                good = (
                    answer.to_public_payload() == {"answer": "not found", "citations": []}
                    if expected == "not found"
                    else bool(answer.claims and answer.claims[0].value == expected and answer.citations)
                )
                rows.append(dict(question=question, passed=good, answer=answer.to_public_payload()))
                out.write_text(json.dumps(rows, indent=2))
                print(question, answer.answer, good, flush=True)
            if not all(r["passed"] for r in rows):
                raise RuntimeError("Reader regression")
        finally:
            app.repo._conn.close()


if __name__ == "__main__":
    main()
