#!/usr/bin/env python3
"""Build fail-closed SOV_D 3R90/3S90 occlusion bitsets.

Input is the reviewed one-degree offline audit.  One means BLOCKED.  Missing,
malformed, out-of-range, or ambiguous runtime queries must also be BLOCKED.
The bitset contains geometry occlusion only; a separate mechanical envelope is
required before illumination or launch.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
SOV_A = HERE.parents[1] / "A"
DEFAULT_INPUT = HERE / "evidence" / "geometry-audit-1deg.json"
DEFAULT_OUTPUT = HERE / "runtime-mask.json"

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
SOURCE_KINDS = {
    **{source_id: "ILLUMINATOR" for source_id in SOURCE_IDS[:6]},
    "shtilf": "LAUNCHER_CLEARANCE",
    "shtila": "LAUNCHER_CLEARANCE",
}
AZIMUTHS = tuple(range(360))
ELEVATIONS = tuple(range(-20, 91))
AZ_COUNT = len(AZIMUTHS)
EL_COUNT = len(ELEVATIONS)
CELL_COUNT = AZ_COUNT * EL_COUNT
BYTE_COUNT = (CELL_COUNT + 7) // 8


class ContractError(RuntimeError):
    """Fail-closed input or generation error."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractError(message)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def require_sha(value: Any, label: str) -> str:
    require(
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value),
        f"{label}: invalid SHA-256",
    )
    return value


def require_vec3(value: Any, label: str) -> None:
    require(isinstance(value, list) and len(value) == 3, f"{label}: invalid vec3")
    require(
        all(type(component) in (int, float) and math.isfinite(component) for component in value),
        f"{label}: non-finite vec3",
    )


def validate_pinned_source(source: dict[str, Any]) -> None:
    for field, path in (
        ("metaGzipSha256", SOV_A / "meta.json.gz"),
        ("geometryGzipSha256", SOV_A / "geometry.bin.gz"),
        ("registrationSha256", SOV_A / "registration.json"),
    ):
        require(path.is_file(), f"missing pinned source: {path}")
        require(sha256_file(path) == require_sha(source.get(field), field), f"{field}: hash mismatch")
    registration = json.loads((SOV_A / "registration.json").read_text(encoding="utf-8"))
    require(
        registration.get("sourceSha256") == require_sha(source.get("sourceModelSha256"), "source model"),
        "source model hash mismatch",
    )
    require(source.get("triangleCount") == registration.get("sourceTriangles") == 48_925, "triangle count mismatch")
    require(source.get("meshCount") == 81, "mesh count mismatch")


def validate_audit(document: Any) -> dict[str, Any]:
    require(isinstance(document, dict), "audit root must be object")
    require(document.get("schema") == "SOV_D_M22_GEOMETRY_AUDIT_1", "unexpected schema")
    require(document.get("status") == "DESIGN_EVIDENCE_NOT_RUNTIME_AUTHORITY", "unexpected status")
    require(document.get("coordinateFrame") == "BODY_X_BOW_Y_STARBOARD_Z_UP", "frame mismatch")
    method = document.get("method")
    require(isinstance(method, dict), "method missing")
    require(method.get("source") == "EXACT_SOV_A_SOURCE_TRIANGLES_OFFLINE", "source method mismatch")
    require(method.get("selfAssemblyExcluded") is True, "self assembly must be excluded")
    require(method.get("liveRendererRead") is False, "renderer input forbidden")
    require(method.get("mechanicalEnvelopeApplied") is False, "mechanical gate must remain separate")
    require(method.get("launcherEnvelope") == "CENTRE_PLUS_EIGHT_PARALLEL_RAYS", "launcher sweep mismatch")
    require(method.get("rayMaximumDistanceM") == 300.0, "ray range mismatch")
    require(
        method.get("otherArticulatedAssemblies") == "PARKED_SOURCE_POSE_CONSERVATIVE_PREVIEW",
        "parked-pose policy mismatch",
    )
    source = document.get("source")
    require(isinstance(source, dict), "source metadata missing")
    validate_pinned_source(source)
    envelope = document.get("missileEnvelope")
    require(isinstance(envelope, dict), "missile envelope missing")
    require(envelope.get("profileId") == "9M38_URAGAN_EARLY_SIM", "profile mismatch")
    require(envelope.get("lengthM") == 5.55, "length envelope mismatch")
    require(envelope.get("controlSpanM") == 0.86, "control span mismatch")
    require(envelope.get("radiusM") == 0.43, "sweep radius mismatch")
    grid = document.get("grid")
    require(isinstance(grid, dict), "grid missing")
    require(grid.get("azimuthStepDeg") == 1 and grid.get("elevationStepDeg") == 1, "grid must be one degree")
    require(grid.get("azimuthDeg") == list(AZIMUTHS), "azimuth grid mismatch")
    require(grid.get("elevationDeg") == list(ELEVATIONS), "elevation grid mismatch")
    sources = document.get("sources")
    require(isinstance(sources, dict) and set(sources) == set(SOURCE_IDS), "source IDs mismatch")
    for source_id in SOURCE_IDS:
        row = sources[source_id]
        require(isinstance(row, dict), f"{source_id}: row missing")
        require(row.get("kind") == SOURCE_KINDS[source_id], f"{source_id}: kind mismatch")
        require_vec3(row.get("restDirection"), f"{source_id}.restDirection")
        if SOURCE_KINDS[source_id] == "ILLUMINATOR":
            require(row.get("originBasis") == "MODEL_DERIVED_PHASE_CENTRE_PROXY", f"{source_id}: origin basis")
            require_vec3(row.get("originM"), f"{source_id}.originM")
            require(row.get("sweep") == {"kind": "RAY", "sampleCount": 1}, f"{source_id}: sweep")
        else:
            require(row.get("originBasis") == "MODEL_DERIVED_RAIL_SOCKET_PROXY", f"{source_id}: origin basis")
            require_vec3(row.get("pitchPivotM"), f"{source_id}.pitchPivotM")
            sweep = row.get("sweep")
            require(isinstance(sweep, dict), f"{source_id}: sweep missing")
            require(
                sweep.get("kind") == "NINE_RAY_CYLINDER"
                and sweep.get("sampleCount") == 9
                and sweep.get("lengthM") == 5.55
                and sweep.get("radiusM") == 0.43,
                f"{source_id}: launcher sweep mismatch",
            )
        clear_grid = row.get("clearGrid")
        require(isinstance(clear_grid, list) and len(clear_grid) == EL_COUNT, f"{source_id}: elevation rows")
        for elevation_index, clear_row in enumerate(clear_grid):
            require(isinstance(clear_row, list) and len(clear_row) == AZ_COUNT, f"{source_id}: azimuth row {elevation_index}")
            require(all(type(value) is bool for value in clear_row), f"{source_id}: non-boolean clear cell")
    return document


def dilated_blocked(clear_grid: list[list[bool]]) -> tuple[list[list[bool]], int, int]:
    blocked = [[not clear_grid[elevation][azimuth] for azimuth in range(AZ_COUNT)] for elevation in range(EL_COUNT)]
    dilated = [[False] * AZ_COUNT for _ in range(EL_COUNT)]
    raw_count = 0
    for elevation in range(EL_COUNT):
        for azimuth in range(AZ_COUNT):
            if not blocked[elevation][azimuth]:
                continue
            raw_count += 1
            for elevation_delta in (-1, 0, 1):
                adjacent_elevation = elevation + elevation_delta
                if not 0 <= adjacent_elevation < EL_COUNT:
                    continue
                for azimuth_delta in (-1, 0, 1):
                    dilated[adjacent_elevation][(azimuth + azimuth_delta) % AZ_COUNT] = True
    count = sum(sum(row) for row in dilated)
    return dilated, raw_count, count


def pack_blocked(blocked: list[list[bool]]) -> bytes:
    output = bytearray(BYTE_COUNT)
    for elevation in range(EL_COUNT):
        for azimuth in range(AZ_COUNT):
            if blocked[elevation][azimuth]:
                bit_index = elevation * AZ_COUNT + azimuth
                output[bit_index >> 3] |= 1 << (bit_index & 7)
    require(len(output) == BYTE_COUNT, "packed size mismatch")
    return bytes(output)


def compact_source_row(row: dict[str, Any], packed: bytes, raw_count: int, blocked_count: int):
    output: dict[str, Any] = {
        "kind": row["kind"],
        "originBasis": row["originBasis"],
        "restDirection": row["restDirection"],
        "sweep": row["sweep"],
        "rawBlockedCells": raw_count,
        "blockedCells": blocked_count,
        "clearCells": CELL_COUNT - blocked_count,
        "dataBase64": base64.b64encode(packed).decode("ascii"),
        "dataSha256": sha256_bytes(packed),
    }
    if row["kind"] == "ILLUMINATOR":
        output["originM"] = row["originM"]
    else:
        output.update(
            {
                "pitchPivotM": row["pitchPivotM"],
                "behindPitchPivotM": row["behindPitchPivotM"],
                "abovePitchPivotM": row["abovePitchPivotM"],
            }
        )
    return output


def build_document(input_path: Path) -> bytes:
    input_bytes = input_path.read_bytes()
    try:
        audit = json.loads(input_bytes)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ContractError(f"invalid audit JSON: {error}") from error
    validate_audit(audit)
    rows: dict[str, Any] = {}
    for source_id in SOURCE_IDS:
        row = audit["sources"][source_id]
        blocked, raw_count, blocked_count = dilated_blocked(row["clearGrid"])
        packed = pack_blocked(blocked)
        rows[source_id] = compact_source_row(row, packed, raw_count, blocked_count)
    output = {
        "schema": "SOV_D_M22_OCCLUSION_MASK_1",
        "status": "GENERATED_RUNTIME_LOOKUP_DATA",
        "coordinateFrame": "BODY_X_BOW_Y_STARBOARD_Z_UP",
        "authority": {
            "rendererReadAllowed": False,
            "mechanicalEnvelopeIncluded": False,
            "mechanicalEnvelopeRequiredSeparately": True,
            "missingOrInvalidLookup": "BLOCKED",
        },
        "grid": {
            "azimuth": {"count": AZ_COUNT, "minDeg": 0, "maxDeg": 359, "stepDeg": 1, "wrap": True},
            "elevation": {"count": EL_COUNT, "minDeg": -20, "maxDeg": 90, "stepDeg": 1, "wrap": False},
            "cellCountPerSource": CELL_COUNT,
        },
        "dilation": {
            "azimuthRadiusCells": 1,
            "elevationRadiusCells": 1,
            "neighborhood": "CHEBYSHEV_3X3",
            "azimuthBoundary": "WRAP",
            "elevationBoundary": "NO_WRAP",
        },
        "encoding": {
            "bitMeaning": "1_BLOCKED_0_CLEAR",
            "bitOrderWithinByte": "LSB0",
            "flattening": "ELEVATION_MAJOR_ASCENDING_THEN_AZIMUTH_ASCENDING",
            "indexFormula": "elevationIndex*360+azimuthIndex",
            "bytesPerSource": BYTE_COUNT,
            "queryPolicy": "FOUR_ENCLOSING_SAMPLES_ALL_CLEAR",
        },
        "provenance": {
            "inputAuditPath": "docs/sovremenny/D/geometry/evidence/geometry-audit-1deg.json",
            "inputAuditSchema": audit["schema"],
            "inputAuditSha256": sha256_bytes(input_bytes),
            "generatorPath": "docs/sovremenny/D/geometry/build_runtime_mask.py",
            "generatorSha256": sha256_file(Path(__file__).resolve()),
            "reviewedGeometryHelperSha256": audit["source"]["reviewedGeometryHelperSha256"],
            "rayMaximumDistanceM": audit["method"]["rayMaximumDistanceM"],
            "otherArticulatedAssemblies": audit["method"]["otherArticulatedAssemblies"],
            "source": {
                key: audit["source"][key]
                for key in (
                    "sourceModelSha256",
                    "metaGzipSha256",
                    "geometryGzipSha256",
                    "registrationSha256",
                    "triangleCount",
                    "meshCount",
                )
            },
            "missileEnvelope": audit["missileEnvelope"],
        },
        "sourceOrder": list(SOURCE_IDS),
        "sources": rows,
    }
    return (json.dumps(output, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", action="store_true")
    arguments = parser.parse_args()
    try:
        require(arguments.input.is_file(), f"input missing: {arguments.input}")
        generated = build_document(arguments.input)
        if arguments.check:
            require(arguments.output.is_file(), f"output missing: {arguments.output}")
            require(arguments.output.read_bytes() == generated, "runtime mask is stale or non-deterministic")
        else:
            arguments.output.parent.mkdir(parents=True, exist_ok=True)
            arguments.output.write_bytes(generated)
        print(
            json.dumps(
                {
                    "schema": "SOV_D_M22_OCCLUSION_MASK_1",
                    "mode": "CHECK" if arguments.check else "WRITE",
                    "output": str(arguments.output),
                    "bytes": len(generated),
                    "sha256": sha256_bytes(generated),
                    "sources": len(SOURCE_IDS),
                    "cellsPerSource": CELL_COUNT,
                    "bytesPerSource": BYTE_COUNT,
                },
                sort_keys=True,
            )
        )
    except (OSError, KeyError, TypeError, ValueError, ContractError) as error:
        raise SystemExit(f"SOV_D runtime-mask generation failed closed: {error}") from error


if __name__ == "__main__":
    main()
