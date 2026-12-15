#!/usr/bin/env python3
"""Deterministic static gate for the presentation-only 9M38 render asset."""

from __future__ import annotations

import gzip
import importlib.util
import json
import re
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
D = HERE.parent
BUILD_PATH = D / "build.py"


def load_builder():
    spec = importlib.util.spec_from_file_location("sov_d_build", BUILD_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("BUILD_IMPORT_FAILED")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def main() -> int:
    build = load_builder()
    baseline = (ROOT / "Aegis_SIM_v48_WIP_SOV_C.html").read_bytes()
    first, first_js, _ = build.build_bytes(baseline)
    second, second_js, _ = build.build_bytes(baseline)
    opening = list(build.PACKED_MAIN_OPEN_PATTERN.finditer(first))
    order = bool(len(opening) == 1 and all(
        first.index(element_id.encode("ascii")) < opening[0].start()
        for element_id, _ in build.ASSET_SCRIPTS))

    meta = json.loads(gzip.decompress((D / "assets/9m38-meta.json.gz").read_bytes()))
    geometry = gzip.decompress((D / "assets/9m38-geometry.bin.gz").read_bytes())
    ranges = sorted((q["byteOffset"], q["byteOffset"] + q["byteLength"])
                    for q in meta["geometryLayout"].values())
    layout_ok = (len(geometry) == meta["geometryByteLength"] and
                 all(0 <= a < b <= len(geometry) for a, b in ranges) and
                 all(ranges[i][1] <= ranges[i + 1][0]
                     for i in range(len(ranges) - 1)))
    source = first_js.decode("utf-8")
    checks = {
        "byteExactRebuild": first == second and first_js == second_js,
        "assetsBeforePackedModule": order,
        "geometryLayoutInBounds": layout_ok,
        "profileBranchUnique": source.count(
            "if(profileId==='9M38_URAGAN_EARLY_SIM')return sovDBuild9M38RenderMeshD") == 1,
        "meshBuilderUnique": len(re.findall(
            r"function\s+sovDBuild9M38RenderMeshD\s*\(", source)) == 1,
        "presentationOnlyContract": all(token in source for token in (
            "SOV_D_9M38_PRESENTATION_ONLY", "presentationOnly:true",
            "physicsFeedback:false", "SOV_D_9M38_CC_BY_RENDER_MESH")),
        "attributionSourcePinned": meta["source"]["sha256"] ==
            "da39a0e53c14b31def6d92b472324bf5639f463f89201eacab0ea5631c7cfdfd",
        "indexedTriangleCount": meta["triangleCount"] == 724,
    }
    passed = all(checks.values())
    print(json.dumps({
        "schema": "SOV_D_9M38_RENDER_INTEGRATION_STATIC_1",
        "status": "PASS" if passed else "FAIL",
        "checks": checks,
        "candidateBytes": len(first),
        "moduleOffset": opening[0].start() if opening else None,
    }, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
