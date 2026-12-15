#!/usr/bin/env python3
"""Offline 9M38 render-asset converter.

The source GLB is untrusted data: this tool parses its JSON/BIN chunks and never
executes source content.  The resulting geometry is in SI metres, with the
published 5.55 m family length baked into POSITION.  This is a presentation
asset only; simulation collision and aerodynamic envelopes must use the
separate published profile values.
"""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import io
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image, features


SCHEMA = "AEGIS_9M38_RENDER_ASSET_D_1"
SOURCE_SHA256 = "da39a0e53c14b31def6d92b472324bf5639f463f89201eacab0ea5631c7cfdfd"
SOURCE_LENGTH_M = 6.379413926866119
TARGET_LENGTH_M = 5.55
BAKED_SCALE = TARGET_LENGTH_M / SOURCE_LENGTH_M

COMPONENT_DTYPE = {
    5123: np.dtype("<u2"),
    5125: np.dtype("<u4"),
    5126: np.dtype("<f4"),
}
TYPE_WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def deterministic_gzip(data: bytes) -> bytes:
    return gzip.compress(data, compresslevel=9, mtime=0)


def parse_glb(path: Path) -> tuple[dict, bytes]:
    raw = path.read_bytes()
    if sha256(raw) != SOURCE_SHA256:
        raise ValueError(f"unexpected source SHA-256: {sha256(raw)}")
    if len(raw) < 20:
        raise ValueError("truncated GLB")
    magic, version, declared = struct.unpack_from("<4sII", raw, 0)
    if magic != b"glTF" or version != 2 or declared != len(raw):
        raise ValueError("unsupported GLB header")
    cursor = 12
    chunks: list[tuple[int, bytes]] = []
    while cursor < len(raw):
        length, kind = struct.unpack_from("<II", raw, cursor)
        cursor += 8
        data = raw[cursor : cursor + length]
        cursor += length
        if len(data) != length:
            raise ValueError("truncated GLB chunk")
        chunks.append((kind, data))
    if [kind for kind, _ in chunks] != [0x4E4F534A, 0x004E4942]:
        raise ValueError("expected one JSON and one BIN chunk")
    document = json.loads(chunks[0][1])
    binary = chunks[1][1]
    if document["buffers"][0]["byteLength"] != len(binary):
        raise ValueError("BIN length mismatch")
    return document, binary


def accessor_array(document: dict, binary: bytes, accessor_index: int) -> np.ndarray:
    accessor = document["accessors"][accessor_index]
    if accessor.get("sparse"):
        raise ValueError("sparse accessors are not supported")
    dtype = COMPONENT_DTYPE.get(accessor["componentType"])
    width = TYPE_WIDTH.get(accessor["type"])
    if dtype is None or width is None:
        raise ValueError("unsupported accessor format")
    view = document["bufferViews"][accessor["bufferView"]]
    if view.get("buffer", 0) != 0:
        raise ValueError("external buffers are not supported")
    start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    packed = dtype.itemsize * width
    stride = view.get("byteStride", packed)
    if stride < packed:
        raise ValueError("invalid accessor stride")
    count = accessor["count"]
    end = start + (count - 1) * stride + packed if count else start
    if start < 0 or end > len(binary):
        raise ValueError("accessor outside BIN chunk")
    if stride == packed:
        return np.frombuffer(binary, dtype=dtype, count=count * width, offset=start).reshape(count, width).copy()
    rows = np.empty((count, width), dtype=dtype)
    for index in range(count):
        rows[index] = np.frombuffer(binary, dtype=dtype, count=width, offset=start + index * stride)
    return rows


def image_bytes(document: dict, binary: bytes, image_index: int) -> bytes:
    image = document["images"][image_index]
    if image.get("mimeType") != "image/png" or "bufferView" not in image:
        raise ValueError("expected embedded PNG")
    view = document["bufferViews"][image["bufferView"]]
    start = view.get("byteOffset", 0)
    end = start + view["byteLength"]
    if start < 0 or end > len(binary):
        raise ValueError("image outside BIN chunk")
    return binary[start:end]


def webp_512(source: bytes) -> bytes:
    with Image.open(io.BytesIO(source)) as image:
        if image.size != (1024, 1024) or image.mode != "RGB":
            raise ValueError(f"unexpected source texture {image.size} {image.mode}")
        reduced = image.resize((512, 512), Image.Resampling.LANCZOS)
        output = io.BytesIO()
        reduced.save(output, format="WEBP", quality=82, method=6, exact=True)
        return output.getvalue()


def convert(source: Path, output_dir: Path) -> dict:
    document, binary = parse_glb(source)
    extras = document.get("asset", {}).get("extras", {})
    if extras.get("author", "").split(" (")[0] != "azlan" or extras.get("license", "").split(" ")[0] != "CC-BY-4.0":
        raise ValueError("source attribution/license metadata mismatch")

    primitives = document["meshes"][0]["primitives"]
    if len(primitives) != 1 or primitives[0].get("mode", 4) != 4:
        raise ValueError("expected one triangle primitive")
    primitive = primitives[0]
    attrs = primitive["attributes"]
    positions = accessor_array(document, binary, attrs["POSITION"]).astype("<f4")
    normals = accessor_array(document, binary, attrs["NORMAL"]).astype("<f4")
    tangents = accessor_array(document, binary, attrs["TANGENT"]).astype("<f4")
    texcoords = accessor_array(document, binary, attrs["TEXCOORD_0"]).astype("<f4")
    indices = accessor_array(document, binary, primitive["indices"]).reshape(-1)
    if len(positions) != 938 or len(indices) != 2172 or int(indices.max()) >= len(positions):
        raise ValueError("source mesh topology mismatch")

    positions *= np.float32(BAKED_SCALE)
    arrays = [
        ("position", positions),
        ("normal", normals),
        ("tangent", tangents),
        ("uv", texcoords),
        ("index", indices.astype("<u2")),
    ]
    packed = bytearray()
    layout: dict[str, dict] = {}
    for name, array in arrays:
        data = array.tobytes(order="C")
        layout[name] = {
            "byteOffset": len(packed),
            "byteLength": len(data),
            "count": int(array.shape[0]),
            "itemSize": int(array.shape[1]) if array.ndim == 2 else 1,
            "componentType": "FLOAT32" if array.dtype.kind == "f" else "UINT16",
        }
        packed.extend(data)
    geometry = bytes(packed)

    material = document["materials"][primitive["material"]]
    pbr = material["pbrMetallicRoughness"]
    role_to_texture = {
        "baseColor": pbr["baseColorTexture"]["index"],
        "normal": material["normalTexture"]["index"],
        "metallicRoughnessOcclusion": pbr["metallicRoughnessTexture"]["index"],
    }
    textures = []
    for role, texture_index in role_to_texture.items():
        image_index = document["textures"][texture_index]["source"]
        encoded = webp_512(image_bytes(document, binary, image_index))
        textures.append(
            {
                "role": role,
                "mimeType": "image/webp",
                "width": 512,
                "height": 512,
                "sha256": sha256(encoded),
                "uri": "data:image/webp;base64," + base64.b64encode(encoded).decode("ascii"),
            }
        )

    bounds_min = positions.min(axis=0).astype(float).tolist()
    bounds_max = positions.max(axis=0).astype(float).tolist()
    measured_length = bounds_max[0] - bounds_min[0]
    meta = {
        "schema": SCHEMA,
        "profileId": "9M38_URAGAN_EARLY_SIM",
        "presentationOnly": True,
        "source": {
            "title": extras["title"],
            "author": "azlan",
            "platform": "Sketchfab",
            "url": extras["source"],
            "license": "CC BY 4.0",
            "licenseUrl": "https://creativecommons.org/licenses/by/4.0/",
            "sha256": SOURCE_SHA256,
        },
        "changes": [
            "Offline extraction of one indexed triangle mesh",
            "Uniform scale baked from authored 6.379413926866119 m to published-family 5.55 m length",
            "1024 px PNG textures resized to 512 px WebP quality 82",
            "No simulation collision, guidance, or aerodynamic data derived from this render mesh",
        ],
        "axes": {"source": "+X nose, +Y up", "rendererAdapter": "rotate +90 degrees about local Z so +Y is flight-forward"},
        "origin": "body length midpoint on axis",
        "bakedUniformScale": BAKED_SCALE,
        "targetLengthM": TARGET_LENGTH_M,
        "measuredLengthM": measured_length,
        "boundsMinM": bounds_min,
        "boundsMaxM": bounds_max,
        "vertexCount": len(positions),
        "triangleCount": len(indices) // 3,
        "geometryByteLength": len(geometry),
        "geometryLayout": layout,
        "material": {
            "doubleSided": bool(material.get("doubleSided", False)),
            "roughnessFactor": pbr.get("roughnessFactor", 1.0),
            "metallicFactor": pbr.get("metallicFactor", 1.0),
            "sampler": {"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497},
        },
        "physicalEnvelopeNotFromRenderMesh": {
            "diameterM": 0.4,
            "wingSpanM": 0.702,
            "controlSpanM": 0.86,
            "provenance": "PUBLIC_9M38_FAMILY; kept outside geometry authority",
        },
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    artifacts = {
        "9m38-meta.json.gz": deterministic_gzip(canonical_json(meta)),
        "9m38-geometry.bin.gz": deterministic_gzip(geometry),
        "9m38-textures.json.gz": deterministic_gzip(canonical_json(textures)),
    }
    for name, data in artifacts.items():
        (output_dir / name).write_bytes(data)

    converter_sha = sha256(Path(__file__).read_bytes())
    manifest = {
        "schema": "AEGIS_9M38_RENDER_ASSET_MANIFEST_D_1",
        "sourceFile": source.name,
        "sourceSha256": SOURCE_SHA256,
        "converterSha256": converter_sha,
        "pillowVersion": Image.__version__,
        "webpVersion": features.version("webp"),
        "artifacts": {
            name: {"bytes": len(data), "sha256": sha256(data)} for name, data in sorted(artifacts.items())
        },
    }
    (output_dir / "manifest.json").write_bytes(canonical_json(manifest))
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    print(json.dumps(convert(args.source, args.output_dir), ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
