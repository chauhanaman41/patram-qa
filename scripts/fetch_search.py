"""Fetch public BGE weights in bounded ranges and verify the LFS digest."""

import hashlib
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import yaml


def fetch(name):
    cfg = yaml.safe_load(Path(f"configs/models/{name}.yaml").read_text())
    repo, rev = cfg["repo_id"], cfg["revision"]
    dest = Path(cfg["local_dir"])
    dest.mkdir(exist_ok=True, parents=True)
    with httpx.Client(follow_redirects=True, timeout=60) as client:
        data = (
            client.get(f"https://huggingface.co/api/models/{repo}/revision/{rev}?blobs=true")
            .raise_for_status()
            .json()
        )
        assert data["sha"] == rev
        files = {entry["rfilename"]: entry for entry in data["siblings"]}
        for file in [
            "config.json",
            "tokenizer_config.json",
            "tokenizer.json",
            "special_tokens_map.json",
            "sentencepiece.bpe.model",
            "model.safetensors",
            "pytorch_model.bin",
        ]:
            if file not in files or (file == "pytorch_model.bin" and "model.safetensors" in files):
                continue
            meta = files[file]
            size = meta["size"]
            url = f"https://huggingface.co/{repo}/resolve/{rev}/{file}"
            target = dest / file
            tmp = target.with_suffix(target.suffix + ".partial")

            def matches(path, size=size, meta=meta):
                if not path.exists() or path.stat().st_size != size:
                    return False
                with path.open("rb") as f:
                    if "lfs" in meta:
                        return hashlib.file_digest(f, "sha256").hexdigest() == meta["lfs"]["sha256"]
                    return hashlib.sha1(f"blob {size}\0".encode() + f.read()).hexdigest() == meta["blobId"]

            if matches(target):
                continue
            step = 8 * 1024**2

            def part(start, size=size, step=step, url=url, tmp=tmp):
                end = min(start + step, size) - 1
                for attempt in range(5):
                    try:
                        r = client.get(url, headers={"Range": f"bytes={start}-{end}"}).raise_for_status()
                        if len(r.content) != end - start + 1:
                            raise ValueError("bad length")
                        if size > step and r.headers.get("Content-Range") != f"bytes {start}-{end}/{size}":
                            raise ValueError("bad range")
                        with tmp.open("r+b") as f:
                            f.seek(start)
                            f.write(r.content)
                        return start
                    except Exception:
                        if attempt == 4:
                            raise
                        time.sleep(2**attempt)

            with tmp.open("wb") as f:
                f.truncate(size)
            with ThreadPoolExecutor(max_workers=6) as pool:
                for i, _ in enumerate(pool.map(part, range(0, size, step))):
                    if i % 25 == 0:
                        print(name, file, i * step, size, flush=True)
            if not matches(tmp):
                raise ValueError(f"Digest mismatch for {file}")
            tmp.replace(target)
        (dest / "revision.txt").write_text(rev)
        print("Verified", repo, flush=True)


if __name__ == "__main__":
    for model in ["reranker", "embedder"]:
        fetch(model)
