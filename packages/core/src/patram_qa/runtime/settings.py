"""Validated configuration loader with strict unknown-key rejection and redacted hashing."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any
from uuid import UUID

import yaml
from pydantic import BaseModel, ConfigDict, Field

from patram_qa.contracts.common import canonical_digest

SECRET_KEYS = {
    "database_url",
    "redis_url",
    "search_url",
    "hf_token",
    "s3_secret_key",
    "s3_access_key",
    "password",
    "api_key",
    "authorization",
}


class StrictCfg(BaseModel):
    model_config = ConfigDict(extra="forbid")


class StorageSettings(StrictCfg):
    backend: str = "sqlite_local"
    database_url: str = "sqlite:///var/patram.db"
    redis_url: str = "redis://127.0.0.1:6379/0"
    search_url: str = "http://127.0.0.1:9200"
    s3_endpoint: str = "http://127.0.0.1:9000"
    s3_bucket: str = "patram-evidence"
    s3_access_key: str = ""
    s3_secret_key: str = ""
    objects_dir: str = "var/objects"
    rendered_dir: str = "var/rendered"
    indexes_dir: str = "var/indexes"
    cache_dir: str = "var/cache"
    runs_dir: str = "var/runs"
    tmp_dir: str = "var/tmp"
    backups_dir: str = "var/backups"


class IngestSettings(StrictCfg):
    max_file_bytes: int = 262_144_000
    max_pages: int = 5000
    max_tile_pixels: int = 40_000_000
    cpu_workers: int = 2
    page_dpi: int = 120
    crop_dpi: int = 300
    retry_dpi: int = 400
    crop_pad_pt: float = 24.0


class InferenceSettings(StrictCfg):
    reader: str = "native"
    use_indictrans: bool = False
    use_qwen: bool = False
    precision: str = "bf16"
    adapter_path: str | None = None
    model_root: str = "var/models/patram1.5-7b"
    model_id: str = "bharatgenai/Patram1.5-7B"
    model_revision: str = "02bef1fe7f87ee19288aacca852a7314567e3d96"
    adapter_revision: str | None = None
    model_endpoint: str = "http://127.0.0.1:8010"
    total_token_cap: int = 32768
    input_token_cap: int = 28672
    output_token_reserve: int = 4096
    timeout_seconds: int = 180
    max_retries: int = 1
    gpu_concurrency: int = 1
    do_sample: bool = False


class SearchSettings(StrictCfg):
    neural: bool = False
    hits_per_channel: int = 60
    rrf_k: int = 60
    rerank_top_k: int = 40
    expand_top_k: int = 12
    max_verify_groups: int = 6
    rescue_lexical_depth: int = 120
    bm25_k1: float = 1.2
    bm25_b: float = 0.75
    enable_page_support_bonus: bool = False
    enable_page_diversity: bool = True


class CalibrationSettings(StrictCfg):
    artifact_path: str = "var/cache/calibrator.json"
    rescue_margin: float = 0.10
    target_false_answer_upper: float = 0.05


class LoggingSettings(StrictCfg):
    level: str = "INFO"
    log_raw_prompts: bool = False
    trace_retention_days: int = 30
    tmp_expiry_hours: int = 24


class Settings(StrictCfg):
    profile: str = "local"
    workspace_id: UUID = UUID("00000000-0000-4000-8000-000000000001")
    seed: int = 42
    decimal_precision: int = 38
    fiscal_calendar_start_month: int = 4
    timezone: str = "UTC"
    storage: StorageSettings = Field(default_factory=StorageSettings)
    ingest: IngestSettings = Field(default_factory=IngestSettings)
    inference: InferenceSettings = Field(default_factory=InferenceSettings)
    search: SearchSettings = Field(default_factory=SearchSettings)
    calibration: CalibrationSettings = Field(default_factory=CalibrationSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)

    def redacted_dict(self) -> dict[str, Any]:
        def _redact(obj: Any) -> Any:
            if isinstance(obj, dict):
                return {
                    k: ("***REDACTED***" if k.lower() in SECRET_KEYS and v else _redact(v))
                    for k, v in obj.items()
                }
            if isinstance(obj, list):
                return [_redact(i) for i in obj]
            return obj

        return _redact(self.model_dump(mode="json"))

    def config_hash(self) -> str:
        return canonical_digest(self.redacted_dict())


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], value)
        else:
            out[key] = value
    return out


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"Config file {path} must contain a YAML mapping")
    return data


def load_settings(
    profile: str | None = None,
    *,
    config_dir: Path | str = "configs",
    overrides: dict[str, Any] | None = None,
) -> Settings:
    """Precedence: CLI overrides > environment > selected profile > defaults."""
    cfg_root = Path(config_dir)
    selected_profile = profile or os.environ.get("PATRAM_PROFILE", "local")
    merged = _read_yaml(cfg_root / "default.yaml")
    merged = _deep_merge(merged, _read_yaml(cfg_root / f"{selected_profile}.yaml"))

    env_map: dict[str, tuple[str, str]] = {
        "DATABASE_URL": ("storage", "database_url"),
        "REDIS_URL": ("storage", "redis_url"),
        "SEARCH_URL": ("storage", "search_url"),
        "S3_ENDPOINT": ("storage", "s3_endpoint"),
        "S3_BUCKET": ("storage", "s3_bucket"),
        "S3_ACCESS_KEY": ("storage", "s3_access_key"),
        "S3_SECRET_KEY": ("storage", "s3_secret_key"),
        "MODEL_ROOT": ("inference", "model_root"),
        "PATRAM_READER": ("inference", "reader"),
        "PATRAM_INDICTRANS": ("inference", "use_indictrans"),
        "PATRAM_QWEN": ("inference", "use_qwen"),
        "PATRAM_PRECISION": ("inference", "precision"),
        "ADAPTER_PATH": ("inference", "adapter_path"),
        "MODEL_REVISION": ("inference", "model_revision"),
        "ADAPTER_REVISION": ("inference", "adapter_revision"),
        "MODEL_ENDPOINT": ("inference", "model_endpoint"),
        "LOG_LEVEL": ("logging", "level"),
    }
    for env_key, (section, field) in env_map.items():
        val = os.environ.get(env_key)
        if val:
            merged.setdefault(section, {})[field] = val

    if os.environ.get("PATRAM_WORKSPACE_ID"):
        merged["workspace_id"] = os.environ["PATRAM_WORKSPACE_ID"]
    if os.environ.get("PATRAM_NEURAL_SEARCH"):
        merged.setdefault("search", {})["neural"] = os.environ["PATRAM_NEURAL_SEARCH"] == "1"
    if os.environ.get("PATRAM_LOG_RAW_PROMPTS") is not None:
        merged.setdefault("logging", {})["log_raw_prompts"] = os.environ[
            "PATRAM_LOG_RAW_PROMPTS"
        ].lower() in ("1", "true", "yes")
    if overrides:
        merged = _deep_merge(merged, overrides)
    return Settings.model_validate(merged)
