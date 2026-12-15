#!/usr/bin/env python3
"""Build the offline SOV_D M-22/3R90 line-of-sight geometry audit.

The source is the source-pinned SOV_A mesh, never the live Three.js scene.
The result is design evidence for a fixed-step 2-D lookup.  Rendering remains
read-only and mechanical train/elevation limits remain a separate gate.

Body frame: +X bow, +Y starboard, +Z up.  Azimuth zero is the bow and is
positive to starboard.  The six 3R90 Orekh/OP-3 rows cast one phase-centre ray.  Each
3S90 launcher row casts the centre ray plus eight parallel rays around the
0.860 m 9M38M1-family analog control-span envelope adopted conservatively for
the early-profile clearance cylinder.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
from typing import Any

import numpy as np


HERE = Path(__file__).resolve().parent
SOV_C_AUDIT_PATH = HERE.parents[1] / "C" / "audit_geometry.py"
EVIDENCE = HERE / "evidence"

SOURCE_IDS = (
    "orekh1",
    "orekh2",
    "orekh3",
    "orekh4",
    "orekh5",
    "orekh6",
    "shtilf",
    "shtila",
)
ILLUMINATOR_IDS = SOURCE_IDS[:6]
LAUNCHER_IDS = SOURCE_IDS[6:]

# 9M38M1's exact 5.55 m family envelope is used for collision clearance.  The
# early 9M38 body is approximately 5.50 m; using the longer public envelope is
# conservative.  The 0.860 m control span is an ANALOG_9M38M1 value, not an
# early-9M38 precision claim.
MISSILE_LENGTH_M = 5.55
MISSILE_RADIUS_M = 0.860 / 2.0
RAY_MAXIMUM_DISTANCE_M = 300.0

# MODEL_DERIVED_RAIL_SOCKET_PROXY.  Both centres sit behind the pitch pivot in
# the current pointing direction.  These are visual-model measurements, not
# claimed 3S90 engineering dimensions.
LAUNCHER_BEHIND_PIVOT_M = {"shtilf": 0.152, "shtila": 0.149}
LAUNCHER_ABOVE_PIVOT_M = {"shtilf": 1.23, "shtila": 1.23}
LAUNCHER_REST_DIRECTION = {
    "shtilf": np.array([1.0, 0.0, 0.0], dtype=np.float64),
    "shtila": np.array([-1.0, 0.0, 0.0], dtype=np.float64),
}


class ContractError(RuntimeError):
    """Fail-closed source or output contract violation."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractError(message)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_c_geometry_helpers():
    """Load the reviewed exact-source decoder/BVH without copying it."""
    require(SOV_C_AUDIT_PATH.is_file(), f"missing reviewed helper: {SOV_C_AUDIT_PATH}")
    spec = importlib.util.spec_from_file_location("sov_c_geometry_helper", SOV_C_AUDIT_PATH)
    require(spec is not None and spec.loader is not None, "cannot load reviewed helper")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def finite_vector(value: np.ndarray, label: str) -> np.ndarray:
    vector = np.asarray(value, dtype=np.float64)
    require(vector.shape == (3,), f"{label}: expected vec3")
    require(bool(np.all(np.isfinite(vector))), f"{label}: non-finite vec3")
    return vector


def unit(vector: np.ndarray, label: str) -> np.ndarray:
    vector = finite_vector(vector, label)
    length = float(np.linalg.norm(vector))
    require(length > 1e-9, f"{label}: zero vector")
    return vector / length


def phase_centre_proxy(vertices: np.ndarray, rest_direction: np.ndarray) -> np.ndarray:
    """Centroid of the forward-most one percent of registered mesh vertices."""
    rest = unit(rest_direction, "rest direction")
    projection = vertices @ rest
    cutoff = float(np.quantile(projection, 0.99, method="linear"))
    selected = vertices[projection >= cutoff - 1e-12]
    require(len(selected) > 0, "empty phase-centre vertex selection")
    return selected.mean(axis=0)


def source_contracts(helper, assemblies: dict[str, Any], mesh_vertices: dict[str, np.ndarray]):
    contracts: dict[str, dict[str, Any]] = {}
    for source_id in ILLUMINATOR_IDS:
        assembly = assemblies[source_id]
        rest = np.array([-1.0, 0.0, 0.0] if source_id in ("orekh5", "orekh6") else [1.0, 0.0, 0.0])
        mesh_name = f"{source_id}.{assembly['root']['name']}.0"
        vertices = mesh_vertices[mesh_name]
        proxy = phase_centre_proxy(vertices, rest)
        contracts[source_id] = {
            "id": source_id,
            "kind": "ILLUMINATOR",
            # The source registration used the widespread but misleading
            # "MR-90" label. Preserve MR90_* only as a legacy internal ID;
            # human-facing evidence names the physical 3R90/OP-3 director.
            "label": assembly["label"].replace(
                "MR-90 Orekh (Front Dome)", "3R90 Orekh / OP-3"
            ),
            "assemblyPrefix": source_id + ".",
            "originBasis": "MODEL_DERIVED_PHASE_CENTRE_PROXY",
            "originM": proxy,
            "restDirection": rest,
            "sweep": {"kind": "RAY", "sampleCount": 1},
        }

    for source_id in LAUNCHER_IDS:
        assembly = assemblies[source_id]
        child = assembly["root"]["children"][0]
        pitch_pivot = helper.viewer_to_sim(child["pivot"])
        contracts[source_id] = {
            "id": source_id,
            "kind": "LAUNCHER_CLEARANCE",
            "label": assembly["label"],
            "assemblyPrefix": source_id + ".",
            "originBasis": "MODEL_DERIVED_RAIL_SOCKET_PROXY",
            "pitchPivotM": pitch_pivot,
            "restDirection": LAUNCHER_REST_DIRECTION[source_id],
            "behindPitchPivotM": LAUNCHER_BEHIND_PIVOT_M[source_id],
            "abovePitchPivotM": LAUNCHER_ABOVE_PIVOT_M[source_id],
            "sweep": {
                "kind": "NINE_RAY_CYLINDER",
                "sampleCount": 9,
                "lengthM": MISSILE_LENGTH_M,
                "radiusM": MISSILE_RADIUS_M,
            },
        }
    return contracts


def direction_basis(azimuth_rad: float, elevation_rad: float):
    cosine = math.cos(elevation_rad)
    direction = unit(
        np.array(
            [cosine * math.cos(azimuth_rad), cosine * math.sin(azimuth_rad), math.sin(elevation_rad)],
            dtype=np.float64,
        ),
        "candidate direction",
    )
    side = unit(np.array([-math.sin(azimuth_rad), math.cos(azimuth_rad), 0.0]), "side")
    up = unit(np.cross(direction, side), "up")
    require(abs(float(direction @ side)) < 1e-10, "direction/side basis is not orthogonal")
    require(abs(float(direction @ up)) < 1e-10, "direction/up basis is not orthogonal")
    return direction, side, up


def rays_for(contract: dict[str, Any], azimuth_rad: float, elevation_rad: float):
    direction, side, up = direction_basis(azimuth_rad, elevation_rad)
    if contract["kind"] == "ILLUMINATOR":
        # Advance two centimetres so the source face cannot self-hit from
        # floating-point noise.  The entire source assembly is also excluded.
        return [(contract["originM"] + direction * 0.02, direction)]

    centre = (
        contract["pitchPivotM"]
        - direction * contract["behindPitchPivotM"]
        + up * contract["abovePitchPivotM"]
    )
    tail = centre - direction * (MISSILE_LENGTH_M / 2.0)
    origins = [tail]
    for index in range(8):
        angle = index * math.tau / 8.0
        origins.append(
            tail
            + side * (math.cos(angle) * MISSILE_RADIUS_M)
            + up * (math.sin(angle) * MISSILE_RADIUS_M)
        )
    return [(origin, direction) for origin in origins]


def json_value(value: Any):
    if isinstance(value, np.ndarray):
        return [round(float(component), 6) for component in value]
    if isinstance(value, (np.floating, float)):
        return round(float(value), 6)
    if isinstance(value, (np.integer, int)):
        return int(value)
    raise TypeError(type(value).__name__)


def angular_runs(values: list[bool], azimuths: list[int]) -> list[dict[str, Any]]:
    if not any(values):
        return []
    if all(values):
        return [{"startDeg": 0, "endDeg": azimuths[-1], "wrapsZero": False}]
    count = len(values)
    start = next(index for index in range(count) if values[index] and not values[index - 1])
    runs: list[dict[str, Any]] = []
    index = start
    while True:
        begin = index
        while values[index % count]:
            index += 1
        start_degree = azimuths[begin % count]
        end_degree = azimuths[(index - 1) % count]
        runs.append(
            {"startDeg": start_degree, "endDeg": end_degree, "wrapsZero": end_degree < start_degree}
        )
        while not values[index % count]:
            index += 1
        if index % count == start:
            break
    return runs


def cast_cell(bvh, names: list[str], excluded: set[int], rays):
    hits: list[tuple[str, float]] = []
    for origin, direction in rays:
        hit_id, distance = bvh.cast(
            origin,
            direction,
            excluded,
            RAY_MAXIMUM_DISTANCE_M,
        )
        if hit_id is not None:
            hits.append((names[hit_id], round(float(distance), 4)))
    if not hits:
        return True, None, None, 0
    hits.sort(key=lambda row: (row[1], row[0]))
    return False, hits[0][0], hits[0][1], len(hits)


def run(azimuth_step: int, elevation_step: int, output: Path) -> dict[str, Any]:
    helper = load_c_geometry_helpers()
    meta, triangles, labels, names, mesh_vertices, assemblies = helper.load_source_geometry()
    registration = json.loads(helper.REGISTRATION_PATH.read_text(encoding="utf-8"))
    require(len(triangles) == registration["sourceTriangles"] == 48_925, "source triangle mismatch")
    require(len(names) == 81, "source mesh count mismatch")

    contracts = source_contracts(helper, assemblies, mesh_vertices)
    azimuths = list(range(0, 360, azimuth_step))
    elevations = list(range(-20, 91, elevation_step))
    name_to_id = {name: index for index, name in enumerate(names)}
    result: dict[str, Any] = {
        "schema": "SOV_D_M22_GEOMETRY_AUDIT_1",
        "status": "DESIGN_EVIDENCE_NOT_RUNTIME_AUTHORITY",
        "coordinateFrame": "BODY_X_BOW_Y_STARBOARD_Z_UP",
        "method": {
            "source": "EXACT_SOV_A_SOURCE_TRIANGLES_OFFLINE",
            "rayMaximumDistanceM": RAY_MAXIMUM_DISTANCE_M,
            "selfAssemblyExcluded": True,
            "otherArticulatedAssemblies": "PARKED_SOURCE_POSE_CONSERVATIVE_PREVIEW",
            "liveRendererRead": False,
            "mechanicalEnvelopeApplied": False,
            "launcherEnvelope": "CENTRE_PLUS_EIGHT_PARALLEL_RAYS",
            "note": "Runtime must combine this occlusion mask with a separate fail-closed mechanical gate.",
        },
        "source": {
            "sourceModelSha256": registration["sourceSha256"],
            "metaGzipSha256": sha256_file(helper.META_PATH),
            "geometryGzipSha256": sha256_file(helper.GEOMETRY_PATH),
            "registrationSha256": sha256_file(helper.REGISTRATION_PATH),
            "reviewedGeometryHelperSha256": sha256_file(SOV_C_AUDIT_PATH),
            "triangleCount": int(len(triangles)),
            "meshCount": len(names),
        },
        "missileEnvelope": {
            "profileId": "9M38_URAGAN_EARLY_SIM",
            "lengthM": MISSILE_LENGTH_M,
            "lengthBasis": "ANALOG_9M38M1_LENGTH_CONSERVATIVE_ENVELOPE",
            "earlyLengthApproxM": 5.50,
            "diameterM": 0.400,
            "controlSpanM": 0.860,
            "radiusM": MISSILE_RADIUS_M,
            "radiusBasis": "ANALOG_9M38M1_CONTROL_SPAN_HALF",
        },
        "grid": {
            "azimuthStepDeg": azimuth_step,
            "elevationStepDeg": elevation_step,
            "azimuthDeg": azimuths,
            "elevationDeg": elevations,
        },
        "sources": {},
    }

    for source_id in SOURCE_IDS:
        contract = contracts[source_id]
        excluded = {
            label_id
            for name, label_id in name_to_id.items()
            if name.startswith(contract["assemblyPrefix"])
        }
        require(excluded, f"{source_id}: no self assembly meshes found")
        # Filtering the few self-assembly triangles once is byte-equivalent to
        # asking every BVH leaf to exclude them on every ray.  It also keeps a
        # one-degree audit practical without changing any geometry decision.
        included_triangles = ~np.isin(labels, tuple(excluded), assume_unique=False)
        source_bvh = helper.TriangleBvh(triangles[included_triangles], labels[included_triangles])
        clear_grid: list[list[bool]] = []
        nearest_hit_grid: list[list[str | None]] = []
        hit_ray_count_grid: list[list[int]] = []
        hit_counts: dict[str, int] = {}
        for elevation_deg in elevations:
            clear_row: list[bool] = []
            hit_row: list[str | None] = []
            ray_count_row: list[int] = []
            for azimuth_deg in azimuths:
                clear, hit_name, _distance, hit_ray_count = cast_cell(
                    source_bvh,
                    names,
                    set(),
                    rays_for(contract, math.radians(azimuth_deg), math.radians(elevation_deg)),
                )
                clear_row.append(clear)
                hit_row.append(hit_name)
                ray_count_row.append(hit_ray_count)
                if hit_name is not None:
                    hit_counts[hit_name] = hit_counts.get(hit_name, 0) + 1
            clear_grid.append(clear_row)
            nearest_hit_grid.append(hit_row)
            hit_ray_count_grid.append(ray_count_row)

        sample_rows: dict[str, Any] = {}
        for target_elevation in (0, 10, 30):
            nearest = min(range(len(elevations)), key=lambda index: abs(elevations[index] - target_elevation))
            sample_rows[str(target_elevation)] = {
                "sampledElevationDeg": elevations[nearest],
                "clearAzimuthRunsDeg": angular_runs(clear_grid[nearest], azimuths),
            }
        cell_count = len(azimuths) * len(elevations)
        clear_count = sum(sum(row) for row in clear_grid)
        source_row: dict[str, Any] = {
            "kind": contract["kind"],
            "label": contract["label"],
            "originBasis": contract["originBasis"],
            "restDirection": contract["restDirection"],
            "selfExcludedMeshCount": len(excluded),
            "sweep": contract["sweep"],
            "clearFraction": round(clear_count / cell_count, 6),
            "topOccluders": [
                {"mesh": name, "blockedCells": count}
                for name, count in sorted(hit_counts.items(), key=lambda item: (-item[1], item[0]))[:12]
            ],
            "sampleRows": sample_rows,
            "clearGrid": clear_grid,
            # Retaining the nearest mesh and number of intersecting envelope
            # rays makes the offline result auditable without storing truth or
            # renderer state in the product runtime.
            "nearestHitGrid": nearest_hit_grid,
            "hitRayCountGrid": hit_ray_count_grid,
        }
        if contract["kind"] == "ILLUMINATOR":
            source_row["originM"] = contract["originM"]
            source_row["role"] = "MR90_3R90_TARGET_ILLUMINATOR"
        else:
            source_row.update(
                {
                    "pitchPivotM": contract["pitchPivotM"],
                    "behindPitchPivotM": contract["behindPitchPivotM"],
                    "abovePitchPivotM": contract["abovePitchPivotM"],
                    "role": "3S90_9M38_RAIL_CLEARANCE",
                }
            )
        result["sources"][source_id] = source_row

    output.parent.mkdir(parents=True, exist_ok=True)
    encoded = (
        json.dumps(result, ensure_ascii=False, separators=(",", ":"), default=json_value) + "\n"
    ).encode("utf-8")
    output.write_bytes(encoded)
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--az-step", type=int, default=1)
    parser.add_argument("--el-step", type=int, default=1)
    parser.add_argument("--output", type=Path, default=EVIDENCE / "geometry-audit-1deg.json")
    arguments = parser.parse_args()
    if arguments.az_step <= 0 or 360 % arguments.az_step or arguments.el_step <= 0:
        parser.error("az-step must divide 360 and both steps must be positive")
    try:
        result = run(arguments.az_step, arguments.el_step, arguments.output)
        print(
            json.dumps(
                {
                    "schema": result["schema"],
                    "output": str(arguments.output),
                    "bytes": arguments.output.stat().st_size,
                    "sha256": sha256_file(arguments.output),
                    "grid": result["grid"],
                    "sources": {
                        source_id: {
                            "kind": result["sources"][source_id]["kind"],
                            "clearFraction": result["sources"][source_id]["clearFraction"],
                        }
                        for source_id in SOURCE_IDS
                    },
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    except (OSError, KeyError, TypeError, ValueError, ContractError) as error:
        raise SystemExit(f"SOV_D geometry audit failed closed: {error}") from error


if __name__ == "__main__":
    main()
