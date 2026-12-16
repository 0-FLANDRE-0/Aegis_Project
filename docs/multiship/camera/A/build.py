#!/usr/bin/env python3
"""Build ENEMY_CAMERA_A from the pinned TRACK_DOMAIN_MEM_A product.

The reviewed stage remains a reversible packed-main delta.  It reuses the
already accepted exact-replacement builder implementation and changes only its
stage-local pins, manifest, output and report paths.
"""

from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
UPSTREAM = ROOT / "docs" / "contact" / "track" / "domain_stability" / "A" / "build.py"
UPSTREAM_SHA256 = "6d0cd31e0cc206042463e96a3ec9dc491e3d372d0bc045183ecebc02a8b287ab"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_upstream():
    if sha256(UPSTREAM) != UPSTREAM_SHA256:
        raise ValueError("UPSTREAM_REVERSIBLE_BUILDER_CHANGED")
    spec = importlib.util.spec_from_file_location("enemy_camera_a_builder", UPSTREAM)
    if spec is None or spec.loader is None:
        raise ValueError("UPSTREAM_BUILDER_IMPORT_FAILED")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> None:
    builder = load_upstream()
    builder.HERE = HERE
    builder.ROOT = ROOT
    builder.BASE = ROOT / "Aegis_SIM_v48_WIP_TRACK_DOMAIN_MEM_A.html"
    builder.OUT = ROOT / "Aegis_SIM_v48_WIP_ENEMY_CAMERA_A.html"
    builder.MANIFEST = HERE / "patches.json"
    builder.BASE_HTML_SHA256 = "0ed4585bcae4b18f97031d2023db1d8238c1eeef4c239be807ec8696ca384365"
    builder.BASE_MAIN_SHA256 = "a3b7b88743f20d37afc9fc8e86cad4578a05598cc0a2dc8276474d99cf74fd83"
    builder.MANIFEST_SCHEMA = "AEGIS_ENEMY_CAMERA_A_PATCH_MANIFEST_1"
    builder.BUILD_SCHEMA = "AEGIS_ENEMY_CAMERA_A_BUILD_1"
    builder.main()


if __name__ == "__main__":
    main()
