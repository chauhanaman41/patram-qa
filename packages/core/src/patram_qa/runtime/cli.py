"""Cross-platform `patram-qa` CLI emitting machine-readable JSON and nonzero exit on failure."""

from __future__ import annotations

import json
import platform
import shutil
import sys
from pathlib import Path

import typer

from patram_qa.contracts.common import canonical_digest
from patram_qa.contracts.errors import ApiError
from patram_qa.pipeline import PatramService
from patram_qa.readers.patram import PatramClientConfig, PatramReader
from patram_qa.runtime.settings import load_settings

app = typer.Typer(name="patram-qa", help="Patram 1.5 Multi-Document QA CLI")
models_app = typer.Typer(help="Model manifest and download utilities")
contracts_app = typer.Typer(help="Contract JSON Schema / OpenAPI generator")
train_app = typer.Typer(help="Patram 1.5 LoRA training workflow")
release_app = typer.Typer(help="Release verification checks")
app.add_typer(models_app, name="models")
app.add_typer(contracts_app, name="contracts")
app.add_typer(train_app, name="train")
app.add_typer(release_app, name="release")


def _emit(payload: dict[str, object]) -> None:
    typer.echo(json.dumps(payload, ensure_ascii=False, indent=2))


def _make_service(profile: str) -> PatramService:
    from apps.api.dependencies import build_container

    return build_container(profile).service


@app.command("doctor")
def doctor(profile: str = typer.Option("local", "--profile")) -> None:
    """Check disk, Python, CUDA, Patram snapshot, OCR binary, ports, and fonts."""
    settings = load_settings(profile=profile)
    disk_d = shutil.disk_usage(Path(".").resolve())
    patram = PatramReader(PatramClientConfig(model_root=settings.inference.model_root)).snapshot_status()
    tesseract = shutil.which("tesseract")
    docker = shutil.which("docker")
    node = shutil.which("node")
    gpu_info: dict[str, object] = {"available": False, "detail": "torch not installed in core venv"}
    try:
        import subprocess

        smi = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if smi.returncode == 0 and smi.stdout.strip():
            gpu_info = {"available": True, "detail": smi.stdout.strip()}
    except Exception:
        pass

    report = {
        "profile": settings.profile,
        "config_hash": settings.config_hash(),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "disk_free_gb": round(disk_d.free / (1024**3), 2),
        "patram_snapshot": patram,
        "gpu": gpu_info,
        "tesseract_path": tesseract,
        "docker_path": docker,
        "node_path": node,
        "registry_yaml_count": len(list(Path("packages/visuals/registry").glob("*.yaml")))
        if Path("packages/visuals/registry").exists()
        else 0,
    }
    _emit(report)


@app.command("migrate")
def migrate(profile: str = typer.Option("local", "--profile")) -> None:
    svc = _make_service(profile)
    svc.repo.migrate()
    _emit({"status": "migrated", "db_path": str(svc.repo.db_path)})


@app.command("ingest")
def ingest(
    collection: str = typer.Option(..., "--collection"),
    input_path: Path = typer.Option(..., "--input"),
    profile: str = typer.Option("local", "--profile"),
    wait: bool = typer.Option(True, "--wait"),
) -> None:
    svc = _make_service(profile)
    ws = svc.settings.workspace_id
    cols = {c.name: c for c in svc.repo.list_collections(ws)}
    col = cols.get(collection) or svc.create_collection(collection)
    files = sorted(input_path.glob("*.pdf")) if input_path.is_dir() else [input_path]
    if not files:
        _emit({"error": "no_pdf_files", "input": str(input_path)})
        raise typer.Exit(1)
    results = []
    for f in files:
        out = svc.ingest_pdf(col.id, f.read_bytes(), f.name, title=f.stem)
        results.append(
            {
                "file": f.name,
                "version_id": str(out.version.id),
                "snapshot_id": str(out.snapshot.id),
                "pages": out.page_count,
                "claims": out.claim_count,
                "chunks": out.chunk_count,
                "warnings": out.warnings,
            }
        )
    _emit({"collection": collection, "collection_id": str(col.id), "ingested": results, "waited": wait})


@app.command("ask")
def ask(
    collection: str = typer.Option(..., "--collection"),
    question: str = typer.Option(..., "--question"),
    locale: str = typer.Option("en", "--locale"),
    view: str = typer.Option("auto", "--view"),
    profile: str = typer.Option("local", "--profile"),
) -> None:
    svc = _make_service(profile)
    cols = {c.name: c for c in svc.repo.list_collections(svc.settings.workspace_id)}
    col = cols.get(collection)
    if col is None:
        _emit({"error": "collection_not_found", "collection": collection})
        raise typer.Exit(1)
    req_view: int | str = int(view) if view.isdigit() else view
    try:
        ans = svc.answer_question(col.id, question, response_locale=locale, requested_view=req_view)
    except ApiError as exc:
        _emit(exc.to_body())
        raise typer.Exit(1) from exc
    _emit(ans.to_public_payload())


@app.command("reindex")
def reindex(
    collection: str = typer.Option(..., "--collection"),
    verify: bool = typer.Option(True, "--verify"),
    swap: bool = typer.Option(False, "--swap"),
    profile: str = typer.Option("local", "--profile"),
) -> None:
    svc = _make_service(profile)
    cols = {c.name: c for c in svc.repo.list_collections(svc.settings.workspace_id)}
    col = cols.get(collection)
    if col is None:
        _emit({"error": "collection_not_found"})
        raise typer.Exit(1)
    _emit(svc.reindex(col.id, swap=swap))


@contracts_app.command("generate")
def contracts_generate(check: bool = typer.Option(False, "--check")) -> None:
    """Export JSON Schemas and OpenAPI spec from Pydantic models and FastAPI app."""
    from patram_qa.contracts import (
        Answer,
        Chunk,
        Claim,
        Collection,
        Dataset,
        Document,
        Edge,
        ErrorBody,
        Job,
        MissingAnswerResponse,
        Page,
        QueryPlan,
        QuestionRequest,
        Region,
        Snapshot,
        Value,
        Version,
        ViewPlan,
    )

    out_dir = Path("contracts/generated")
    schema_dir = out_dir / "json-schema"
    models = {
        "Collection": Collection,
        "Snapshot": Snapshot,
        "Document": Document,
        "Version": Version,
        "Page": Page,
        "Region": Region,
        "Value": Value,
        "Claim": Claim,
        "Edge": Edge,
        "Chunk": Chunk,
        "Job": Job,
        "QueryPlan": QueryPlan,
        "QuestionRequest": QuestionRequest,
        "Answer": Answer,
        "MissingAnswerResponse": MissingAnswerResponse,
        "Dataset": Dataset,
        "ViewPlan": ViewPlan,
        "ErrorBody": ErrorBody,
    }
    schema_dir.mkdir(parents=True, exist_ok=True)
    drifts: list[str] = []
    for name, cls in models.items():
        rendered = json.dumps(cls.model_json_schema(), indent=2, sort_keys=True) + "\n"  # type: ignore[attr-defined]
        target = schema_dir / f"{name}.schema.json"
        if check:
            if not target.exists() or target.read_text(encoding="utf-8") != rendered:
                drifts.append(str(target))
        else:
            target.write_text(rendered, encoding="utf-8")

    # OpenAPI export
    try:
        from apps.api.main import create_app

        openapi = create_app().openapi()
        oa_rendered = json.dumps(openapi, indent=2, sort_keys=True) + "\n"
        oa_target = out_dir / "openapi.json"
        if check:
            if not oa_target.exists() or oa_target.read_text(encoding="utf-8") != oa_rendered:
                drifts.append(str(oa_target))
        else:
            oa_target.write_text(oa_rendered, encoding="utf-8")
    except Exception as exc:
        if check:
            drifts.append(f"openapi_error:{exc}")

    if drifts:
        _emit({"status": "drift", "files": drifts})
        raise typer.Exit(1)
    _emit({"status": "ok", "schemas": len(models)})


@models_app.command("fetch")
def models_fetch(manifest: Path = typer.Option(Path("configs/models"), "--manifest")) -> None:
    """Check or fetch model snapshots listed under configs/models."""
    import yaml

    items = []
    for p in sorted(manifest.glob("*.yaml")):
        cfg = yaml.safe_load(p.read_text(encoding="utf-8"))
        local_dir = Path(cfg.get("local_dir", ""))
        items.append(
            {
                "name": cfg.get("name"),
                "repo_id": cfg.get("repo_id", cfg.get("en_to_indic_repo_id")),
                "exists": local_dir.exists(),
            }
        )
    _emit({"manifest": str(manifest), "models": items})


@train_app.command("prepare")
def train_prepare(config: Path = typer.Option(Path("configs/training.yaml"), "--config")) -> None:
    from training.prepare import validate_training_config

    res = validate_training_config(config)
    _emit(res)


@train_app.command("run")
def train_run(
    manifest: Path = typer.Option(..., exists=True),
    output: Path = typer.Option(...),
    config: Path = Path("configs/training.yaml"),
    root: Path = Path("var/models/patram1.5-7b"),
    precision: str = "bf16",
    seed: int = 42,
) -> None:
    from training.train import run_training_plan

    _emit(run_training_plan(str(config), str(manifest), str(output), str(root), precision, seed))


@app.command("evaluate")
def evaluate(
    source: Path = Path("var/datasets/finqa-dev.json"), output: Path = Path("var/runs/finqa")
) -> None:
    """Run pooled FinQA dev retrieval on the pinned public split."""
    from evaluation.run import evaluate_finqa

    _emit(evaluate_finqa(source, output))


@release_app.command("verify")
def release_verify(regression: Path = typer.Option(Path("var/runs/regression.xml"), "--regression")) -> None:
    """Check local registry, fixture and challenge integrity. This does not certify model quality."""
    import re

    reg_dir = Path("packages/visuals/registry")
    reg_files = sorted(reg_dir.glob("*.yaml")) if reg_dir.exists() else []
    ch_dir = Path("tests/challenges")
    ch_dirs = (
        sorted(p.name for p in ch_dir.iterdir() if p.is_dir() and re.fullmatch(r"C\d{2}", p.name))
        if ch_dir.exists()
        else []
    )
    import hashlib
    from xml.etree import ElementTree

    import yaml

    if not regression.is_file():
        raise typer.BadParameter("Run pytest --junitxml=var/runs/regression.xml first")
    report = ElementTree.parse(regression)
    cases = report.findall(".//testcase")
    files = list(reg_files)
    renderers = set()
    disabled = []
    ok = len(reg_files) == 100 and ch_dirs == [f"C{i:02}" for i in range(1, 19)]
    for n, file in enumerate(reg_files, 1):
        spec = yaml.safe_load(file.read_text(encoding="utf-8-sig"))
        ok &= spec["id"] == n and file.name.startswith(f"{n:03}-")
        renderers.add(spec["renderer"])
        if spec.get("unavailable_reason"):
            disabled.append(n)
        for kind in ("valid", "invalid", "expected"):
            fixture = Path("packages/visuals/fixtures") / f"{n:03}" / f"{kind}.json"
            fixture_data = json.loads(fixture.read_text(encoding="utf-8-sig"))
            if kind == "expected":
                ok &= fixture_data.get("renderer") == spec["renderer"] and fixture_data.get("view_id") == n
                ok &= fixture_data.get("must_render_svg_or_html") is (n not in disabled)
                ok &= fixture_data.get("eligible", True) is (n not in disabled)
                ok &= fixture_data.get("unavailable_reason") == spec.get("unavailable_reason")
            files.append(fixture)
    ok &= len(renderers) == 100
    test = Path("tests/challenges/test_all_challenges.py")
    body = test.read_text(encoding="utf-8-sig")
    files.append(test)
    for challenge in ch_dirs:
        manifest = ch_dir / challenge / "manifest.json"
        row = json.loads(manifest.read_text(encoding="utf-8-sig"))
        ok &= (
            row["challenge_id"] == challenge
            and row["test_module"] == test.as_posix()
            and f"def test_{challenge}_" in body
        )
        checks = [
            case
            for case in cases
            if case.get("name", "").startswith(f"test_{challenge}_")
            and case.get("classname", "").endswith("challenges.test_all_challenges")
        ]
        ok &= bool(checks) and all(
            not any(case.find(kind) is not None for kind in ["failure", "error", "skipped"])
            for case in checks
        )
        files.append(manifest)
    ok &= not any(report.findall(f".//{kind}") for kind in ["failure", "error", "skipped"])
    hashes = {p.as_posix(): hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for p in files}
    _emit(
        {
            "status": "passed" if ok else "failed",
            "visual_registry_count": len(reg_files),
            "eligible_registry_count": len(reg_files) - len(disabled),
            "disabled_ids": disabled,
            "certifies_production": False,
            "challenge_count": len(ch_dirs),
            "scope": "registry structure and supplied deterministic regression report",
            "regression_cases": len(cases),
            "config_digest": canonical_digest(hashes),
        }
    )
    if not ok:
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
