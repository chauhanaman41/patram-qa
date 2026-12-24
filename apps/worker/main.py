"""Celery worker app definition (used in Compose/production profile)."""

from __future__ import annotations

import os

try:
    from celery import Celery

    celery_app = Celery(
        "patram_worker",
        broker=os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/0"),
        backend=os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/0"),
    )
    celery_app.conf.task_acks_late = True
    celery_app.conf.worker_prefetch_multiplier = 1

    @celery_app.task(name="patram.verify_projection")
    def verify_projection(collection_id: str) -> dict[str, object]:
        """Validate links in an existing snapshot without activating a new generation."""
        from uuid import UUID

        from apps.api.dependencies import build_container

        container = build_container()
        try:
            return container.service.reindex(UUID(collection_id), swap=False)
        finally:
            container.repo.close()
except ImportError:
    celery_app = None
