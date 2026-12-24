"""Stream safetensors into smaller files to limit Windows mapping pressure."""

import hashlib
import json
import shutil
import struct
from pathlib import Path


def repack(source: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    index = json.loads((source / "model.safetensors.index.json").read_text())
    groups = []
    for filename in sorted(set(index["weight_map"].values())):
        with (source / filename).open("rb") as f:
            n = struct.unpack("<Q", f.read(8))[0]
            header = json.loads(f.read(n))
            header.pop("__metadata__", None)
            group = []
            size = 0
            for name, row in sorted(header.items(), key=lambda x: x[1]["data_offsets"][0]):
                a, b = row["data_offsets"]
                if group and size + b - a > 384 * 1024**2:
                    groups.append((filename, group))
                    group = []
                    size = 0
                group.append((name, row, a + n + 8, b - a))
                size += b - a
            if group:
                groups.append((filename, group))
    mapping = {}
    for i, (filename, group) in enumerate(groups, 1):
        output = f"model-{i:05d}-of-{len(groups):05d}.safetensors"
        hdr = {"__metadata__": {"format": "pt"}}
        offset = 0
        for name, row, _, length in group:
            hdr[name] = {**row, "data_offsets": [offset, offset + length]}
            offset += length
            mapping[name] = output
        encoded = json.dumps(hdr, separators=(",", ":")).encode()
        encoded += b" " * (-len(encoded) % 8)
        sha = hashlib.sha256()
        with (source / filename).open("rb") as f, (dest / output).open("wb") as w:
            w.write(struct.pack("<Q", len(encoded)))
            w.write(encoded)
            for _, _, start, remaining in group:
                f.seek(start)
                while remaining:
                    data = f.read(min(remaining, 8 * 1024**2))
                    if not data:
                        raise EOFError(filename)
                    sha.update(data)
                    w.write(data)
                    remaining -= len(data)
        with (dest / output).open("rb") as f:
            f.seek(8 + len(encoded))
            verify = hashlib.sha256()
            while data := f.read(8 * 1024**2):
                verify.update(data)
            if sha.digest() != verify.digest():
                raise ValueError(output)
        print(i, len(groups), output, flush=True)
    if mapping.keys() != index["weight_map"].keys():
        raise ValueError("Weight map mismatch")
    for f in source.iterdir():
        if f.is_file() and f.suffix != ".safetensors" and f.name != "model.safetensors.index.json":
            shutil.copyfile(f, dest / f.name)
    (dest / "model.safetensors.index.json").write_text(json.dumps({**index, "weight_map": mapping}))


if __name__ == "__main__":
    repack(Path("var/models/patram1.5-7b"), Path("var/models/patram-small-shards"))
