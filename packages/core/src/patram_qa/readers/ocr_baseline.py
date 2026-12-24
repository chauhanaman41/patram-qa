"""Separate Tesseract OCR baseline control (explicit ToolUnavailableError when absent)."""

from __future__ import annotations

import hashlib
import importlib.util
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from patram_qa.contracts.errors import ToolUnavailableError

from .base import ReaderRequest, ReaderResponse


class TesseractOCRReader:
    """Invokes system Tesseract binary; never simulates OCR when unavailable."""

    model_id = "tesseract_ocr_baseline"
    model_revision = "system"

    def __init__(self, lang: str = "eng", data_dir: str = "var/models") -> None:
        self.lang = lang
        self._exe = shutil.which("tesseract")
        self.data_dir = Path(data_dir)
        self._binding = (
            importlib.util.find_spec("tesserocr") is not None
            and (self.data_dir / f"{lang}.traineddata").is_file()
        )

    def available(self) -> bool:
        return self._exe is not None or self._binding

    def read(self, request: ReaderRequest) -> ReaderResponse:
        if not self.available():
            raise ToolUnavailableError(
                "tesseract_unavailable",
                "Tesseract OCR executable is not installed on PATH. Install tesseract-ocr to run OCR baseline.",
            )
        if not request.image_bytes:
            raise ValueError("TesseractOCRReader requires image_bytes")
        t0 = time.perf_counter()
        texts: list[str] = []
        with tempfile.TemporaryDirectory() as tmp:
            for idx, img_bytes in enumerate(request.image_bytes):
                if not self._exe:
                    from io import BytesIO

                    import tesserocr
                    from PIL import Image

                    with tesserocr.PyTessBaseAPI(path=str(self.data_dir.resolve()), lang=self.lang) as api:
                        api.SetImage(Image.open(BytesIO(img_bytes)).convert("RGB"))
                        texts.append(api.GetUTF8Text())
                    continue
                img_path = Path(tmp) / f"page_{idx}.png"
                img_path.write_bytes(img_bytes)
                proc = subprocess.run(
                    [self._exe, str(img_path), "stdout", "-l", self.lang],
                    capture_output=True,
                    text=True,
                    timeout=120,
                    check=False,
                )
                if proc.returncode != 0:
                    raise ToolUnavailableError(
                        "tesseract_failed",
                        f"Tesseract failed with exit code {proc.returncode}: {proc.stderr[:200]}",
                    )
                texts.append(proc.stdout)
        joined = "\n\n".join(texts)
        digest = hashlib.sha256(joined.encode("utf-8")).hexdigest()
        return ReaderResponse(
            task=request.task,
            payload={"text": joined},
            raw_text=joined,
            raw_artifact_digest=digest,
            model_id=self.model_id,
            model_revision=self.model_revision,
            adapter_revision=None,
            geometry_provider="tesseract_ocr",
            input_tokens=0,
            output_tokens=0,
            latency_ms=(time.perf_counter() - t0) * 1000.0,
        )
