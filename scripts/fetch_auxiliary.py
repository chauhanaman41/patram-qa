"""Fetch the configured weights only, without accepting access terms or running code."""

from pathlib import Path

import yaml
from huggingface_hub import snapshot_download


def main() -> None:
    failures = []
    for name in ("translator", "reranker", "embedder", "planner"):
        cfg = yaml.safe_load(Path(f"configs/models/{name}.yaml").read_text())
        for key, repo in cfg.items():
            if not key.endswith("repo_id"):
                continue
            prefix = key.removesuffix("repo_id")
            dest = Path(cfg["local_dir"]) / prefix.rstrip("_")
            revision = cfg[prefix + "revision"]
            try:
                print("Fetching", repo, flush=True)
                snapshot_download(
                    repo,
                    revision=revision,
                    local_dir=dest,
                    max_workers=2,
                    allow_patterns=[
                        "*.json",
                        "*.txt",
                        "*.model",
                        "*.py",
                        "*.jinja",
                        "*.safetensors",
                        "pytorch_model.bin",
                        "*.spm",
                        "*.bpe",
                        "*.vocab",
                        "*.pt",
                        "LICENSE*",
                        "README*",
                    ],
                    ignore_patterns=["onnx/*", "examples/*", "assets/*"],
                )
                (dest / "revision.txt").write_text(revision)
                print("Downloaded", repo, flush=True)
            except Exception as exc:
                failures.append((repo, type(exc).__name__))
                print("Failed", repo, type(exc).__name__, flush=True)
    if failures:
        raise SystemExit(str(failures))


if __name__ == "__main__":
    main()
