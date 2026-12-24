"""Chat-template and image processor wrapper matching pinned Patram 1.5 contract."""

from __future__ import annotations

import base64
from io import BytesIO
from typing import Any

from patram_qa.readers.patram import build_patram_messages


def decode_b64_images(images_b64: list[str]) -> list[Any]:
    from PIL import Image

    return [Image.open(BytesIO(base64.b64decode(b))).convert("RGB") for b in images_b64]


def prepare_chat_payload(
    prompt: str, image_count: int, context: dict[str, Any] | None = None
) -> list[dict[str, Any]]:
    return build_patram_messages(prompt, image_count, context)
