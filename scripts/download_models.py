"""Download pinned model snapshot using authenticated `hf` CLI."""

from __future__ import annotations

import subprocess

REPO_ID = "bharatgenai/Patram1.5-7B"
REVISION = "02bef1fe7f87ee19288aacca852a7314567e3d96"
LOCAL_DIR = "var/models/patram1.5-7b"


def main() -> None:
    cmd = ["hf", "download", REPO_ID, "--revision", REVISION, "--local-dir", LOCAL_DIR]
    print("Running:", " ".join(cmd))
    raise SystemExit(subprocess.call(cmd))


if __name__ == "__main__":
    main()
