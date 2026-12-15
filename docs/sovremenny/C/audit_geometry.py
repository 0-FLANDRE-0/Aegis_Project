#!/usr/bin/env python3
"""Offline SOV_C AK-630/MR-123 line-of-sight geometry audit.

This tool consumes the source-pinned SOV_A metadata and geometry buffers.  It
never imports the game HTML, Three.js scene, renderer state, or simulation
truth.  The generated grid is design evidence only; the future SOV_C runtime
must embed a reviewed derivative and must not ray-cast the live render mesh.

Body frame: +X bow, +Y starboard, +Z up.  Body azimuth is zero at the bow and
positive to starboard.  The audit samples geometry, not a claimed mechanical
train/elevation envelope.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path

import numpy as np


HERE = Path(__file__).resolve().parent
SOV_A = HERE.parent / "A"
META_PATH = SOV_A / "meta.json.gz"
GEOMETRY_PATH = SOV_A / "geometry.bin.gz"
REGISTRATION_PATH = SOV_A / "registration.json"

SOURCE_IDS = (
    "ak630pf",
    "ak630sf",
    "ak630pa",
    "ak630sa",
    "basstilt1",
    "basstilt2",
)

MOUNT_BINDINGS = {
    "ak630pf": "basstilt1",
    "ak630pa": "basstilt1",
    "ak630sf": "basstilt2",
    "ak630sa": "basstilt2",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def viewer_to_sim(vector) -> np.ndarray:
    q = np.asarray(vector, dtype=np.float64)
    return q[[0, 2, 1]]


def mesh_geometry(mesh: dict, blob: bytes, viewer_origin: np.ndarray):
    vertex = np.frombuffer(
        blob,
        dtype="<f4",
        count=mesh["pos"][1],
        offset=mesh["pos"][0],
    ).reshape(-1, 3).astype(np.float64)
    vertex += viewer_origin
    index = np.frombuffer(
        blob,
        dtype="<u4" if mesh["i32"] else "<u2",
        count=mesh["idx"][1],
        offset=mesh["idx"][0],
    ).reshape(-1, 3)
    vertex = vertex[:, [0, 2, 1]]
    return vertex, index


def load_source_geometry():
    meta = json.loads(gzip.decompress(META_PATH.read_bytes()))
    blob = gzip.decompress(GEOMETRY_PATH.read_bytes())
    rows = []
    mesh_vertices = {}

    for group in meta["statics"]:
        for number, mesh in enumerate(group["meshes"]):
            name = f"{group['cat']}.static.{number}"
            vertices, indices = mesh_geometry(mesh, blob, np.zeros(3))
            rows.append((name, vertices[indices]))
            mesh_vertices[name] = vertices

    def walk(node: dict, parent_origin: np.ndarray, assembly: dict):
        origin = parent_origin + np.asarray(node["local"], dtype=np.float64)
        for number, mesh in enumerate(node["meshes"]):
            name = f"{assembly['id']}.{node['name']}.{number}"
            vertices, indices = mesh_geometry(mesh, blob, origin)
            rows.append((name, vertices[indices]))
            mesh_vertices[name] = vertices
        for child in node["children"]:
            walk(child, origin, assembly)

    for assembly in meta["assemblies"]:
        walk(assembly["root"], np.zeros(3), assembly)

    names = [name for name, _ in rows]
    triangle_counts = [len(triangles) for _, triangles in rows]
    triangles = np.concatenate([triangles for _, triangles in rows], axis=0)
    labels = np.concatenate(
        [np.full(count, number, dtype=np.int32) for number, count in enumerate(triangle_counts)]
    )
    assemblies = {assembly["id"]: assembly for assembly in meta["assemblies"]}
    return meta, triangles, labels, names, mesh_vertices, assemblies


class TriangleBvh:
    """Small deterministic median BVH used only by the offline audit."""

    def __init__(self, triangles: np.ndarray, labels: np.ndarray, leaf_size: int = 24):
        self.triangles = triangles
        self.labels = labels
        self.minimum = triangles.min(axis=1)
        self.maximum = triangles.max(axis=1)
        self.centroid = triangles.mean(axis=1)
        self.leaf_size = leaf_size
        self.nodes = []
        self.root = self._build(np.arange(len(triangles), dtype=np.int32))

    def _build(self, indices: np.ndarray) -> int:
        node_index = len(self.nodes)
        self.nodes.append(None)
        minimum = self.minimum[indices].min(axis=0)
        maximum = self.maximum[indices].max(axis=0)
        if len(indices) <= self.leaf_size:
            self.nodes[node_index] = (minimum, maximum, None, None, indices)
            return node_index
        spread = np.ptp(self.centroid[indices], axis=0)
        axis = int(np.argmax(spread))
        order = np.argsort(self.centroid[indices, axis], kind="mergesort")
        middle = len(indices) // 2
        left = self._build(indices[order[:middle]])
        right = self._build(indices[order[middle:]])
        self.nodes[node_index] = (minimum, maximum, left, right, None)
        return node_index

    @staticmethod
    def _box_hit(origin, direction, minimum, maximum, limit) -> bool:
        near, far = 0.0, limit
        for axis in range(3):
            if abs(direction[axis]) < 1e-12:
                if origin[axis] < minimum[axis] or origin[axis] > maximum[axis]:
                    return False
                continue
            a = (minimum[axis] - origin[axis]) / direction[axis]
            b = (maximum[axis] - origin[axis]) / direction[axis]
            if a > b:
                a, b = b, a
            near, far = max(near, a), min(far, b)
            if far < near:
                return False
        return far >= 0.0 and near <= limit

    def cast(
        self,
        origin: np.ndarray,
        direction: np.ndarray,
        excluded_label_ids: set[int],
        maximum_distance: float,
        minimum_distance: float = 0.025,
    ):
        closest = maximum_distance
        closest_label = None
        stack = [self.root]
        while stack:
            node_index = stack.pop()
            minimum, maximum, left, right, indices = self.nodes[node_index]
            if not self._box_hit(origin, direction, minimum, maximum, closest):
                continue
            if indices is None:
                stack.append(right)
                stack.append(left)
                continue
            if excluded_label_ids:
                indices = indices[
                    ~np.isin(self.labels[indices], tuple(excluded_label_ids), assume_unique=False)
                ]
                if len(indices) == 0:
                    continue
            triangle = self.triangles[indices]
            edge1 = triangle[:, 1] - triangle[:, 0]
            edge2 = triangle[:, 2] - triangle[:, 0]
            p = np.cross(np.broadcast_to(direction, edge2.shape), edge2)
            determinant = np.einsum("ij,ij->i", edge1, p)
            valid = np.abs(determinant) > 1e-10
            if not np.any(valid):
                continue
            inverse = np.zeros_like(determinant)
            inverse[valid] = 1.0 / determinant[valid]
            delta = origin - triangle[:, 0]
            u = np.einsum("ij,ij->i", delta, p) * inverse
            q = np.cross(delta, edge1)
            v = q @ direction * inverse
            distance = np.einsum("ij,ij->i", edge2, q) * inverse
            valid &= (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1.0 + 1e-9)
            valid &= (distance >= minimum_distance) & (distance < closest)
            if not np.any(valid):
                continue
            candidates = np.flatnonzero(valid)
            local = candidates[int(np.argmin(distance[candidates]))]
            closest = float(distance[local])
            closest_label = int(self.labels[indices[local]])
        return closest_label, closest if closest_label is not None else None


def source_contracts(assemblies: dict, mesh_vertices: dict):
    contracts = {}
    for source_id in SOURCE_IDS:
        assembly = assemblies[source_id]
        root = assembly["root"]
        yaw_pivot = viewer_to_sim(root["pivot"])
        child = root["children"][0]
        pitch_pivot = viewer_to_sim(child["pivot"])
        contract = {
            "id": source_id,
            "kind": "GUN" if source_id.startswith("ak630") else "DIRECTOR",
            "label": assembly["label"],
            "assemblyPrefix": source_id + ".",
            "yawPivotM": yaw_pivot,
            "pitchPivotM": pitch_pivot,
            "pitchOffsetM": pitch_pivot - yaw_pivot,
        }
        if contract["kind"] == "GUN":
            outward = viewer_to_sim(root["out"])
            outward /= np.linalg.norm(outward)
            pitch_mesh_name = f"{source_id}.{child['name']}.0"
            vertices = mesh_vertices[pitch_mesh_name]
            lead = float(np.max((vertices - pitch_pivot) @ outward))
            contract.update(
                {
                    "restOut": outward,
                    "restAzimuthRad": math.atan2(outward[1], outward[0]),
                    "muzzleLeadM": lead,
                    "directorId": MOUNT_BINDINGS[source_id],
                }
            )
        contracts[source_id] = contract
    return contracts


def rotate_xy(vector: np.ndarray, angle: float) -> np.ndarray:
    cosine, sine = math.cos(angle), math.sin(angle)
    return np.array(
        [cosine * vector[0] - sine * vector[1], sine * vector[0] + cosine * vector[1], vector[2]],
        dtype=np.float64,
    )


def ray_for(contract: dict, azimuth_rad: float, elevation_rad: float):
    cosine = math.cos(elevation_rad)
    direction = np.array(
        [cosine * math.cos(azimuth_rad), cosine * math.sin(azimuth_rad), math.sin(elevation_rad)],
        dtype=np.float64,
    )
    if contract["kind"] == "GUN":
        yaw_delta = azimuth_rad - contract["restAzimuthRad"]
        pitch_pivot = contract["yawPivotM"] + rotate_xy(contract["pitchOffsetM"], yaw_delta)
        origin = pitch_pivot + direction * (contract["muzzleLeadM"] + 0.02)
    else:
        # The source antenna is small compared with ship structure.  Using the
        # pitch pivot avoids inventing an RF phase-centre offset.
        origin = contract["pitchPivotM"] + direction * 0.02
    return origin, direction


def angular_runs(values: list[bool], azimuths: list[int]):
    """Return wrap-aware inclusive runs for a boolean azimuth row."""
    if not any(values):
        return []
    if all(values):
        return [{"startDeg": 0, "endDeg": 360 - (azimuths[1] - azimuths[0]), "wrapsZero": False}]
    count = len(values)
    start = next(index for index in range(count) if values[index] and not values[index - 1])
    runs, index = [], start
    while True:
        begin = index
        while values[index % count]:
            index += 1
        start_degree = azimuths[begin % count]
        end_degree = azimuths[(index - 1) % count]
        runs.append(
            {
                "startDeg": start_degree,
                "endDeg": end_degree,
                "wrapsZero": end_degree < start_degree,
            }
        )
        while not values[index % count]:
            index += 1
        if index % count == start:
            break
    return runs


def json_value(value):
    if isinstance(value, np.ndarray):
        return [round(float(q), 6) for q in value]
    if isinstance(value, (np.floating, float)):
        return round(float(value), 6)
    if isinstance(value, (np.integer, int)):
        return int(value)
    raise TypeError(type(value).__name__)


def svg_report(result: dict) -> str:
    azimuths = result["grid"]["azimuthDeg"]
    elevations = result["grid"]["elevationDeg"]
    panel_width, panel_height = 720, 184
    left, top, plot_width, plot_height = 54, 28, 630, 124
    width, height = panel_width, panel_height * len(SOURCE_IDS) + 30
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#101820"/>',
        '<style>text{font-family:system-ui,sans-serif;fill:#dbe6ec;font-size:11px}.title{font-size:13px;font-weight:700}.axis{stroke:#8ca0aa;stroke-width:.5}.blocked{fill:#9a4242}.clear{fill:#317b70}</style>',
        '<text x="18" y="18" class="title">SOV_C exact-source geometry audit · green clear / red blocked</text>',
    ]
    cell_width = plot_width / len(azimuths)
    cell_height = plot_height / len(elevations)
    for panel, source_id in enumerate(SOURCE_IDS):
        y0 = 24 + panel * panel_height
        source = result["sources"][source_id]
        parts.append(
            f'<text x="{left}" y="{y0 + 16}" class="title">{source_id} · {source["kind"]} · clear {source["clearFraction"]:.3f}</text>'
        )
        grid = source["clearGrid"]
        for row, values in enumerate(reversed(grid)):
            y = y0 + top + row * cell_height
            run_start, run_value = 0, values[0]
            for column in range(1, len(values) + 1):
                value = values[column] if column < len(values) else None
                if value == run_value:
                    continue
                x = left + run_start * cell_width
                run_width = (column - run_start) * cell_width + 0.05
                css = "clear" if run_value else "blocked"
                parts.append(
                    f'<rect class="{css}" x="{x:.2f}" y="{y:.2f}" width="{run_width:.2f}" height="{cell_height + 0.05:.2f}"/>'
                )
                run_start, run_value = column, value
        for degree in (0, 90, 180, 270, 360):
            x = left + degree / 360 * plot_width
            parts.append(f'<line class="axis" x1="{x:.2f}" x2="{x:.2f}" y1="{y0 + top}" y2="{y0 + top + plot_height}"/>')
            parts.append(f'<text x="{x - 7:.2f}" y="{y0 + top + plot_height + 14}">{degree}</text>')
        for degree in (-20, 0, 30, 60, 90):
            y = y0 + top + (elevations[-1] - degree) / (elevations[-1] - elevations[0]) * plot_height
            parts.append(f'<line class="axis" x1="{left}" x2="{left + plot_width}" y1="{y:.2f}" y2="{y:.2f}"/>')
            parts.append(f'<text x="{left - 34}" y="{y + 4:.2f}">{degree}°</text>')
    parts.append('</svg>')
    return "\n".join(parts) + "\n"


def run(azimuth_step: int, elevation_step: int, output: Path, svg: Path):
    meta, triangles, labels, names, mesh_vertices, assemblies = load_source_geometry()
    registration = json.loads(REGISTRATION_PATH.read_text())
    if len(triangles) != registration["sourceTriangles"]:
        raise RuntimeError(
            f"source triangle mismatch: {len(triangles)} != {registration['sourceTriangles']}"
        )
    bvh = TriangleBvh(triangles, labels)
    contracts = source_contracts(assemblies, mesh_vertices)
    azimuths = list(range(0, 360, azimuth_step))
    elevations = list(range(-20, 91, elevation_step))
    name_to_id = {name: number for number, name in enumerate(names)}
    result = {
        "schema": "SOV_C_GEOMETRY_AUDIT_1",
        "status": "DESIGN_EVIDENCE_NOT_RUNTIME_AUTHORITY",
        "coordinateFrame": "BODY_X_BOW_Y_STARBOARD_Z_UP",
        "method": {
            "source": "EXACT_SOV_A_SOURCE_TRIANGLES_OFFLINE",
            "rayMaximumDistanceM": 300,
            "selfAssemblyExcluded": True,
            "otherArticulatedAssemblies": "PARKED_SOURCE_POSE_CONSERVATIVE_PREVIEW",
            "liveRendererRead": False,
            "mechanicalEnvelopeApplied": False,
            "note": "Grid is an audit preview. Runtime mask requires review, conservative dilation, and an explicit mechanical envelope.",
        },
        "source": {
            "sourceModelSha256": registration["sourceSha256"],
            "metaGzipSha256": sha256(META_PATH),
            "geometryGzipSha256": sha256(GEOMETRY_PATH),
            "registrationSha256": sha256(REGISTRATION_PATH),
            "triangleCount": int(len(triangles)),
            "meshCount": len(names),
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
        clear_grid, hit_grid, distance_grid = [], [], []
        hit_counts = {}
        for elevation_deg in elevations:
            clear_row, hit_row, distance_row = [], [], []
            elevation = math.radians(elevation_deg)
            for azimuth_deg in azimuths:
                origin, direction = ray_for(contract, math.radians(azimuth_deg), elevation)
                hit_id, distance = bvh.cast(origin, direction, excluded, 300.0)
                hit_name = names[hit_id] if hit_id is not None else None
                clear_row.append(hit_name is None)
                hit_row.append(hit_name)
                distance_row.append(None if distance is None else round(distance, 4))
                if hit_name is not None:
                    hit_counts[hit_name] = hit_counts.get(hit_name, 0) + 1
            clear_grid.append(clear_row)
            hit_grid.append(hit_row)
            distance_grid.append(distance_row)
        sample_rows = {}
        for elevation in (0, 10, 30):
            nearest = min(range(len(elevations)), key=lambda i: abs(elevations[i] - elevation))
            sample_rows[str(elevation)] = {
                "sampledElevationDeg": elevations[nearest],
                "clearAzimuthRunsDeg": angular_runs(clear_grid[nearest], azimuths),
            }
        clear_count = sum(sum(row) for row in clear_grid)
        source = {
            "kind": contract["kind"],
            "label": contract["label"],
            "yawPivotM": contract["yawPivotM"],
            "pitchPivotM": contract["pitchPivotM"],
            "selfExcludedMeshCount": len(excluded),
            "clearFraction": round(clear_count / (len(azimuths) * len(elevations)), 6),
            "topOccluders": [
                {"mesh": name, "blockedCells": count}
                for name, count in sorted(hit_counts.items(), key=lambda item: (-item[1], item[0]))[:12]
            ],
            "sampleRows": sample_rows,
            "clearGrid": clear_grid,
            "hitGrid": hit_grid,
            "hitDistanceM": distance_grid,
        }
        if contract["kind"] == "GUN":
            source.update(
                {
                    "restOut": contract["restOut"],
                    "muzzleLeadM": round(contract["muzzleLeadM"], 6),
                    "directorId": contract["directorId"],
                    "integralSearchRadar": False,
                    "integralTrackingRadar": False,
                }
            )
        else:
            source.update(
                {
                    "system": "MR-123_VYMPEL_BASS_TILT",
                    "role": "EXTERNAL_GUN_FIRE_CONTROL_DIRECTOR",
                }
            )
        result["sources"][source_id] = source

    # Port/starboard geometry should be almost mirrored, but the exact source is
    # intentionally audited rather than forced symmetric.
    mirror_pairs = (("ak630pf", "ak630sf"), ("ak630pa", "ak630sa"), ("basstilt1", "basstilt2"))
    result["mirrorAudit"] = []
    for port, starboard in mirror_pairs:
        left = np.asarray(result["sources"][port]["clearGrid"], dtype=bool)
        right = np.asarray(result["sources"][starboard]["clearGrid"], dtype=bool)
        mirror_columns = [(-index) % len(azimuths) for index in range(len(azimuths))]
        mismatch = int(np.count_nonzero(left != right[:, mirror_columns]))
        result["mirrorAudit"].append(
            {
                "port": port,
                "starboard": starboard,
                "mismatchCells": mismatch,
                "totalCells": int(left.size),
                "mismatchFraction": round(mismatch / left.size, 6),
                "forcedSymmetry": False,
            }
        )

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, ensure_ascii=False, separators=(",", ":"), default=json_value) + "\n"
    )
    svg.write_text(svg_report(result))
    compact = {
        source_id: {
            "clearFraction": result["sources"][source_id]["clearFraction"],
            "sampleRows": result["sources"][source_id]["sampleRows"],
            "topOccluders": result["sources"][source_id]["topOccluders"][:3],
        }
        for source_id in SOURCE_IDS
    }
    print(json.dumps({"grid": result["grid"], "sources": compact, "mirror": result["mirrorAudit"]}, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--az-step", type=int, default=2)
    parser.add_argument("--el-step", type=int, default=2)
    parser.add_argument("--output", type=Path, default=HERE / "evidence" / "geometry-audit.json")
    parser.add_argument("--svg", type=Path, default=HERE / "evidence" / "coverage-audit.svg")
    args = parser.parse_args()
    if args.az_step <= 0 or 360 % args.az_step or args.el_step <= 0:
        parser.error("az-step must divide 360 and both steps must be positive")
    run(args.az_step, args.el_step, args.output, args.svg)


if __name__ == "__main__":
    main()
