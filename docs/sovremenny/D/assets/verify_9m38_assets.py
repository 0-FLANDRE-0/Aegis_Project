#!/usr/bin/env python3
"""Validate committed 9M38 presentation assets and optional regeneration."""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import io
import json
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from convert_9m38_glb import SCHEMA, convert


HERE = Path(__file__).resolve().parent


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate(root: Path) -> dict:
    manifest = json.loads((root / "manifest.json").read_text())
    for name, expected in manifest["artifacts"].items():
        path = root / name
        assert path.stat().st_size == expected["bytes"], name
        assert digest(path) == expected["sha256"], name

    meta = json.loads(gzip.decompress((root / "9m38-meta.json.gz").read_bytes()))
    assert meta["schema"] == SCHEMA
    assert meta["presentationOnly"] is True
    assert meta["source"]["license"] == "CC BY 4.0"
    assert meta["vertexCount"] == 938
    assert meta["triangleCount"] == 724
    geometry = gzip.decompress((root / "9m38-geometry.bin.gz").read_bytes())
    assert len(geometry) == meta["geometryByteLength"] == 49368
    layout = meta["geometryLayout"]
    pos = layout["position"]
    xyz = np.frombuffer(geometry, dtype="<f4", count=pos["count"] * 3, offset=pos["byteOffset"]).reshape(-1, 3)
    measured = float(xyz[:, 0].max() - xyz[:, 0].min())
    assert abs(measured - 5.55) <= 0.001, measured
    index = layout["index"]
    ix = np.frombuffer(geometry, dtype="<u2", count=index["count"], offset=index["byteOffset"])
    assert int(ix.max()) < len(xyz)

    textures = json.loads(gzip.decompress((root / "9m38-textures.json.gz").read_bytes()))
    assert [row["role"] for row in textures] == ["baseColor", "normal", "metallicRoughnessOcclusion"]
    for row in textures:
        prefix, encoded = row["uri"].split(",", 1)
        assert prefix == "data:image/webp;base64"
        raw = base64.b64decode(encoded, validate=True)
        assert hashlib.sha256(raw).hexdigest() == row["sha256"]
        with Image.open(io.BytesIO(raw)) as image:
            assert image.format == "WEBP"
            assert image.size == (512, 512)
    return {
        "schema": meta["schema"],
        "geometryBytesRaw": len(geometry),
        "measuredLengthM": measured,
        "textures": {row["role"]: len(base64.b64decode(row["uri"].split(",", 1)[1])) for row in textures},
        "artifactHashes": {name: digest(root / name) for name in sorted(manifest["artifacts"])},
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path)
    args = parser.parse_args()
    report = {"committed": validate(HERE)}
    if args.source:
        with tempfile.TemporaryDirectory(prefix="aegis-9m38-") as temporary:
            regenerated = Path(temporary)
            convert(args.source, regenerated)
            report["regenerated"] = validate(regenerated)
            names = ["9m38-meta.json.gz", "9m38-geometry.bin.gz", "9m38-textures.json.gz"]
            report["byteIdentical"] = all((HERE / name).read_bytes() == (regenerated / name).read_bytes() for name in names)
            assert report["byteIdentical"]
    print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
