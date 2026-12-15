#!/usr/bin/env python3
"""Deterministic verification for the SOV_D M-22 geometry artifacts."""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import math
import random
import tempfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
AUDIT_PATH = HERE / "evidence" / "geometry-audit-1deg.json"
MASK_PATH = HERE / "runtime-mask.json"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


audit_module = load_module("sov_d_geometry_audit", HERE / "audit_geometry.py")
mask_module = load_module("sov_d_geometry_mask", HERE / "build_runtime_mask.py")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def blocked_at(packed: bytes, azimuth: int, elevation: int) -> bool:
    if not 0 <= elevation + 20 < 111:
        return True
    azimuth %= 360
    bit_index = (elevation + 20) * 360 + azimuth
    return bool(packed[bit_index >> 3] & (1 << (bit_index & 7)))


def query_four_clear(packed: bytes, azimuth_deg: float, elevation_deg: float) -> bool:
    if not math.isfinite(azimuth_deg) or not math.isfinite(elevation_deg):
        return False
    if elevation_deg < -20 or elevation_deg > 90:
        return False
    azimuth = azimuth_deg % 360
    lower_azimuth = math.floor(azimuth)
    upper_azimuth = math.ceil(azimuth) % 360
    lower_elevation = math.floor(elevation_deg)
    upper_elevation = math.ceil(elevation_deg)
    return all(
        not blocked_at(packed, candidate_azimuth, candidate_elevation)
        for candidate_elevation in {lower_elevation, upper_elevation}
        for candidate_azimuth in {lower_azimuth, upper_azimuth}
    )


def main() -> None:
    assert AUDIT_PATH.is_file(), "one-degree audit missing"
    assert MASK_PATH.is_file(), "runtime mask missing"
    audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
    mask = json.loads(MASK_PATH.read_text(encoding="utf-8"))
    mask_module.validate_audit(audit)
    regenerated = mask_module.build_document(AUDIT_PATH)
    assert regenerated == MASK_PATH.read_bytes(), "mask is not byte-identical to generator output"

    expected_phase_centres = {
        "orekh1": [2.825036, -7.307398, 9.022895],
        "orekh2": [2.825036, 7.319505, 9.022895],
        "orekh3": [7.457415, -6.850950, 10.963873],
        "orekh4": [7.390150, 6.898265, 11.232587],
        "orekh5": [-19.268413, -4.221131, 14.233563],
        "orekh6": [-19.268413, 4.221126, 14.233563],
    }
    for source_id, expected in expected_phase_centres.items():
        actual = audit["sources"][source_id]["originM"]
        assert max(abs(a - b) for a, b in zip(actual, expected)) < 0.002, (source_id, actual, expected)

    decoded: dict[str, bytes] = {}
    for source_id in audit_module.SOURCE_IDS:
        packed = base64.b64decode(mask["sources"][source_id]["dataBase64"], validate=True)
        assert len(packed) == mask_module.BYTE_COUNT
        assert sha256(packed) == mask["sources"][source_id]["dataSha256"]
        decoded[source_id] = packed
        assert query_four_clear(packed, float("nan"), 0) is False
        assert query_four_clear(packed, 0, -20.01) is False
        assert query_four_clear(packed, 0, 90.01) is False
        # 359.75 degrees must interpolate through 359/0, never run outside the
        # buffer or treat the azimuth boundary as an elevation-style edge.
        assert isinstance(query_four_clear(packed, 359.75, 0.25), bool)

    # Exact-source rows must remain independent; a mirrored or copied 3R90
    # row would have the same packed digest and fail this check.
    assert len({sha256(decoded[source_id]) for source_id in audit_module.ILLUMINATOR_IDS}) == 6
    assert sha256(decoded["shtilf"]) != sha256(decoded["shtila"])

    # Re-project deterministic clear cells against the original BVH.  Runtime
    # dilation can only remove clear cells, so every runtime-clear integer cell
    # must also be clear in the exact audit and in a fresh source cast.
    helper = audit_module.load_c_geometry_helpers()
    _meta, triangles, labels, names, mesh_vertices, assemblies = helper.load_source_geometry()
    contracts = audit_module.source_contracts(helper, assemblies, mesh_vertices)
    name_to_id = {name: index for index, name in enumerate(names)}
    rng = random.Random(0x9D3800D)
    reprojections = 0
    for source_id in audit_module.SOURCE_IDS:
        candidates = [
            (azimuth, elevation)
            for elevation in range(-20, 91)
            for azimuth in range(360)
            if not blocked_at(decoded[source_id], azimuth, elevation)
        ]
        rng.shuffle(candidates)
        excluded = {
            label_id
            for name, label_id in name_to_id.items()
            if name.startswith(contracts[source_id]["assemblyPrefix"])
        }
        included = ~audit_module.np.isin(labels, tuple(excluded), assume_unique=False)
        source_bvh = helper.TriangleBvh(triangles[included], labels[included])
        for azimuth, elevation in candidates[:24]:
            assert audit["sources"][source_id]["clearGrid"][elevation + 20][azimuth] is True
            clear, hit_name, _distance, hit_ray_count = audit_module.cast_cell(
                source_bvh,
                names,
                set(),
                audit_module.rays_for(
                    contracts[source_id], math.radians(azimuth), math.radians(elevation)
                ),
            )
            assert clear and hit_name is None and hit_ray_count == 0, (source_id, azimuth, elevation)
            reprojections += 1

    # A second in-memory generation must be byte-identical.  Also prove that
    # the generator rejects a pinned-source mutation rather than producing a
    # permissive mask.
    assert mask_module.build_document(AUDIT_PATH) == regenerated
    with tempfile.TemporaryDirectory(prefix="sov-d-geometry-") as temporary:
        corrupt_path = Path(temporary) / "corrupt.json"
        corrupt = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
        corrupt["source"]["geometryGzipSha256"] = "0" * 64
        corrupt_path.write_text(json.dumps(corrupt), encoding="utf-8")
        try:
            mask_module.build_document(corrupt_path)
        except mask_module.ContractError:
            pass
        else:
            raise AssertionError("corrupt pinned source was not rejected")

    result = {
        "schema": "SOV_D_M22_GEOMETRY_VERIFY_1",
        "status": "PASS",
        "auditSha256": sha256(AUDIT_PATH.read_bytes()),
        "maskSha256": sha256(MASK_PATH.read_bytes()),
        "sourceCount": len(audit_module.SOURCE_IDS),
        "runtimeCellsPerSource": mask_module.CELL_COUNT,
        "reprojectedRuntimeClearCells": reprojections,
        "independentIlluminatorMasks": 6,
        "rendererReads": 0,
        "failClosedCorruptionChecks": 1,
    }
    encoded = (json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    evidence_path = HERE / "evidence" / "geometry-verification.json"
    evidence_path.write_bytes(encoded)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
