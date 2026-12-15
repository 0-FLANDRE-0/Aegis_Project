#!/usr/bin/env python3
"""Build the deterministic SOV_C runtime occlusion bitsets.

The input is the reviewed one-degree offline geometry audit.  Runtime data is
fail-closed: a set bit means BLOCKED, malformed input aborts generation, and
the output contract declares that missing/invalid lookups must be blocked.

This tool never reads the game HTML, Three.js, renderer state, or simulation
truth.  Mechanical train/elevation limits remain a separate runtime gate.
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
DEFAULT_INPUT = HERE / "evidence" / "geometry-audit-1deg.json"
DEFAULT_OUTPUT = HERE / "runtime-mask.json"
SOV_A = HERE.parent / "A"

SOURCE_IDS = (
    "ak630pf",
    "ak630sf",
    "ak630pa",
    "ak630sa",
    "basstilt1",
    "basstilt2",
)
SOURCE_KINDS = {
    "ak630pf": "GUN",
    "ak630sf": "GUN",
    "ak630pa": "GUN",
    "ak630sa": "GUN",
    "basstilt1": "DIRECTOR",
    "basstilt2": "DIRECTOR",
}

AUDIT_SCHEMA = "SOV_C_GEOMETRY_AUDIT_1"
OUTPUT_SCHEMA = "SOV_C_OCCLUSION_MASK_1"
COORDINATE_FRAME = "BODY_X_BOW_Y_STARBOARD_Z_UP"
AZIMUTHS = tuple(range(360))
ELEVATIONS = tuple(range(-20, 91))
AZ_COUNT = len(AZIMUTHS)
EL_COUNT = len(ELEVATIONS)
CELL_COUNT = AZ_COUNT * EL_COUNT
BYTE_COUNT = (CELL_COUNT + 7) // 8


class ContractError(RuntimeError):
    """Raised when fail-closed source validation rejects an input."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractError(message)


def require_sha256(value: Any, label: str) -> str:
    require(
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value),
        f"{label}: expected lowercase SHA-256",
    )
    return value


def require_finite_vector(value: Any, length: int, label: str) -> None:
    require(isinstance(value, list) and len(value) == length, f"{label}: invalid vector")
    require(
        all(type(component) in (int, float) and math.isfinite(component) for component in value),
        f"{label}: non-finite vector",
    )


def validate_pinned_source(source: dict[str, Any]) -> None:
    expected_files = {
        "metaGzipSha256": SOV_A / "meta.json.gz",
        "geometryGzipSha256": SOV_A / "geometry.bin.gz",
        "registrationSha256": SOV_A / "registration.json",
    }
    for field, path in expected_files.items():
        require(path.is_file(), f"pinned source missing: {path}")
        declared = require_sha256(source.get(field), f"source.{field}")
        require(sha256_file(path) == declared, f"source.{field}: pinned file hash mismatch")

    model_sha = require_sha256(source.get("sourceModelSha256"), "source.sourceModelSha256")
    registration = json.loads((SOV_A / "registration.json").read_text(encoding="utf-8"))
    require(registration.get("sourceSha256") == model_sha, "source model hash mismatch")
    require(source.get("triangleCount") == 48_925, "source triangle count mismatch")
    require(source.get("meshCount") == 81, "source mesh count mismatch")
    require(
        registration.get("sourceTriangles") == source["triangleCount"],
        "registration triangle count mismatch",
    )


def validate_audit(document: Any) -> dict[str, Any]:
    require(isinstance(document, dict), "audit root must be an object")
    require(document.get("schema") == AUDIT_SCHEMA, "unexpected audit schema")
    require(
        document.get("status") == "DESIGN_EVIDENCE_NOT_RUNTIME_AUTHORITY",
        "unexpected audit review status",
    )
    require(document.get("coordinateFrame") == COORDINATE_FRAME, "coordinate frame mismatch")

    method = document.get("method")
    require(isinstance(method, dict), "audit method missing")
    require(method.get("source") == "EXACT_SOV_A_SOURCE_TRIANGLES_OFFLINE", "audit source mismatch")
    require(method.get("selfAssemblyExcluded") is True, "self assembly must be excluded")
    require(method.get("liveRendererRead") is False, "live renderer input is forbidden")
    require(method.get("mechanicalEnvelopeApplied") is False, "mechanical limits must remain separate")
    require(method.get("rayMaximumDistanceM") == 300, "ray range mismatch")
    require(
        method.get("otherArticulatedAssemblies") == "PARKED_SOURCE_POSE_CONSERVATIVE_PREVIEW",
        "unexpected articulated-assembly bake policy",
    )

    source = document.get("source")
    require(isinstance(source, dict), "audit source metadata missing")
    validate_pinned_source(source)

    grid = document.get("grid")
    require(isinstance(grid, dict), "audit grid missing")
    require(grid.get("azimuthStepDeg") == 1, "azimuth step must be one degree")
    require(grid.get("elevationStepDeg") == 1, "elevation step must be one degree")
    require(grid.get("azimuthDeg") == list(AZIMUTHS), "azimuth grid must be 0..359")
    require(grid.get("elevationDeg") == list(ELEVATIONS), "elevation grid must be -20..90")

    sources = document.get("sources")
    require(isinstance(sources, dict), "audit sources missing")
    require(set(sources) == set(SOURCE_IDS), "audit source IDs missing or unexpected")
    for source_id in SOURCE_IDS:
        row = sources[source_id]
        require(isinstance(row, dict), f"{source_id}: source row missing")
        require(row.get("kind") == SOURCE_KINDS[source_id], f"{source_id}: kind mismatch")
        require_finite_vector(row.get("yawPivotM"), 3, f"{source_id}.yawPivotM")
        require_finite_vector(row.get("pitchPivotM"), 3, f"{source_id}.pitchPivotM")
        clear_grid = row.get("clearGrid")
        require(isinstance(clear_grid, list) and len(clear_grid) == EL_COUNT, f"{source_id}: row count")
        for elevation_index, clear_row in enumerate(clear_grid):
            require(
                isinstance(clear_row, list) and len(clear_row) == AZ_COUNT,
                f"{source_id}: azimuth count at elevation index {elevation_index}",
            )
            require(
                all(type(value) is bool for value in clear_row),
                f"{source_id}: non-boolean clearGrid value at elevation index {elevation_index}",
            )
    return document


def dilated_blocked(clear_grid: list[list[bool]]) -> tuple[list[list[bool]], int, int]:
    raw = [[not clear_grid[elevation][azimuth] for azimuth in range(AZ_COUNT)] for elevation in range(EL_COUNT)]
    dilated = [[False] * AZ_COUNT for _ in range(EL_COUNT)]
    raw_count = 0
    for elevation in range(EL_COUNT):
        for azimuth in range(AZ_COUNT):
            if not raw[elevation][azimuth]:
                continue
            raw_count += 1
            for elevation_delta in (-1, 0, 1):
                adjacent_elevation = elevation + elevation_delta
                if adjacent_elevation < 0 or adjacent_elevation >= EL_COUNT:
                    continue  # Elevation never wraps.
                for azimuth_delta in (-1, 0, 1):
                    adjacent_azimuth = (azimuth + azimuth_delta) % AZ_COUNT
                    dilated[adjacent_elevation][adjacent_azimuth] = True
    dilated_count = sum(sum(value for value in row) for row in dilated)
    return dilated, raw_count, dilated_count


def pack_blocked(blocked: list[list[bool]]) -> bytes:
    packed = bytearray(BYTE_COUNT)
    for elevation in range(EL_COUNT):
        for azimuth in range(AZ_COUNT):
            if blocked[elevation][azimuth]:
                bit_index = elevation * AZ_COUNT + azimuth
                packed[bit_index >> 3] |= 1 << (bit_index & 7)
    require(len(packed) == BYTE_COUNT, "internal packed byte count mismatch")
    return bytes(packed)


def build_document(audit_path: Path) -> bytes:
    input_bytes = audit_path.read_bytes()
    try:
        audit = json.loads(input_bytes)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ContractError(f"invalid audit JSON: {error}") from error
    validate_audit(audit)

    source_rows: dict[str, Any] = {}
    for source_id in SOURCE_IDS:
        source = audit["sources"][source_id]
        blocked, raw_count, blocked_count = dilated_blocked(source["clearGrid"])
        packed = pack_blocked(blocked)
        source_rows[source_id] = {
            "blockedCells": blocked_count,
            "clearCells": CELL_COUNT - blocked_count,
            "dataBase64": base64.b64encode(packed).decode("ascii"),
            "dataSha256": sha256_bytes(packed),
            "kind": SOURCE_KINDS[source_id],
            "rawBlockedCells": raw_count,
        }

    output = {
        "schema": OUTPUT_SCHEMA,
        "status": "GENERATED_RUNTIME_LOOKUP_DATA",
        "coordinateFrame": COORDINATE_FRAME,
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
            "elevationBoundary": "OUT_OF_RANGE_SKIPPED_NO_WRAP",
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
            "inputAuditPath": "docs/sovremenny/C/evidence/geometry-audit-1deg.json",
            "inputAuditSchema": audit["schema"],
            "inputAuditStatus": audit.get("status"),
            "inputAuditSha256": sha256_bytes(input_bytes),
            "generatorPath": "docs/sovremenny/C/build_runtime_mask.py",
            "generatorSha256": sha256_file(Path(__file__).resolve()),
            "rayMaximumDistanceM": audit["method"]["rayMaximumDistanceM"],
            "otherArticulatedAssemblies": audit["method"].get("otherArticulatedAssemblies"),
            "source": {
                "sourceModelSha256": audit["source"]["sourceModelSha256"],
                "metaGzipSha256": audit["source"]["metaGzipSha256"],
                "geometryGzipSha256": audit["source"]["geometryGzipSha256"],
                "registrationSha256": audit["source"]["registrationSha256"],
                "triangleCount": audit["source"]["triangleCount"],
                "meshCount": audit["source"]["meshCount"],
            },
        },
        "sourceOrder": list(SOURCE_IDS),
        "sources": source_rows,
    }
    return (
        json.dumps(output, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode("utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail unless the existing output is byte-identical; do not write",
    )
    arguments = parser.parse_args()

    try:
        require(arguments.input.is_file(), f"input audit missing: {arguments.input}")
        generated = build_document(arguments.input)
        digest = sha256_bytes(generated)
        if arguments.check:
            require(arguments.output.is_file(), f"runtime mask missing: {arguments.output}")
            require(arguments.output.read_bytes() == generated, "runtime mask is stale or non-deterministic")
        else:
            arguments.output.parent.mkdir(parents=True, exist_ok=True)
            arguments.output.write_bytes(generated)
        print(
            json.dumps(
                {
                    "schema": OUTPUT_SCHEMA,
                    "mode": "CHECK" if arguments.check else "WRITE",
                    "output": str(arguments.output),
                    "bytes": len(generated),
                    "sha256": digest,
                    "sources": len(SOURCE_IDS),
                    "cellsPerSource": CELL_COUNT,
                    "bytesPerSource": BYTE_COUNT,
                },
                sort_keys=True,
            )
        )
    except (OSError, KeyError, TypeError, ValueError, ContractError) as error:
        raise SystemExit(f"SOV_C runtime-mask generation failed closed: {error}") from error


if __name__ == "__main__":
    main()
