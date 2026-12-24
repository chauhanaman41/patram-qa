"""FastAPI dependency container wired to PatramService."""

from __future__ import annotations

from dataclasses import dataclass

from patram_qa.pipeline import PatramService
from patram_qa.runtime.settings import Settings, load_settings
from patram_qa.storage.objects import LocalObjectStore
from patram_qa.storage.sqlite_local import LocalRepository


@dataclass
class AppContainer:
    settings: Settings
    repo: LocalRepository
    objects: LocalObjectStore
    service: PatramService


_default_container: AppContainer | None = None


def build_container(
    profile: str | None = None, *, db_path: str | None = None, objects_dir: str | None = None
) -> AppContainer:
    settings = load_settings(profile=profile)
    resolved_db = db_path or settings.storage.database_url.replace("sqlite:///", "")
    resolved_obj = objects_dir or settings.storage.objects_dir
    repo: LocalRepository
    objects: LocalObjectStore
    if settings.storage.backend == "postgres":
        from patram_qa.storage.remote import PostgresRepository, S3ObjectStore, S3ObjectStoreConfig

        cfg = settings.storage
        repo = PostgresRepository(cfg.database_url)
        objects = (
            LocalObjectStore(objects_dir)
            if objects_dir
            else S3ObjectStore(
                S3ObjectStoreConfig(cfg.s3_endpoint, cfg.s3_bucket, cfg.s3_access_key, cfg.s3_secret_key)
            )
        )
    elif settings.storage.backend == "sqlite_local" and (
        db_path or settings.storage.database_url.startswith("sqlite:///")
    ):
        repo = LocalRepository(resolved_db)
        objects = LocalObjectStore(resolved_obj)
    else:
        raise ValueError("Unsupported storage backend or mismatched database URL")
    svc = PatramService(settings, repo, objects)
    return AppContainer(settings=settings, repo=repo, objects=objects, service=svc)


def get_container() -> AppContainer:
    global _default_container
    if _default_container is None:
        _default_container = build_container()
    return _default_container
