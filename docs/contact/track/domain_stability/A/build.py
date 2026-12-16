#!/usr/bin/env python3
"""Build the reversible TRACK_DOMAIN_MEM_A candidate from pinned SOV_D.

The stage owns integration seams only.  Every executable change must be listed
in ``patches.json`` as an exact replacement or a hash-pinned local module
insertion.  An empty manifest is deliberately rejected.
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import importlib.util
import json
import re
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
BASE = ROOT / "Aegis_SIM_v48_WIP_SOV_D.html"
OUT = ROOT / "Aegis_SIM_v48_WIP_TRACK_DOMAIN_MEM_A.html"
MANIFEST = HERE / "patches.json"
PACKER = ROOT / "docs" / "contact" / "track" / "B" / "build.py"

BASE_HTML_SHA256 = "543370ce5dd1999e9cb0c454232be4a7033479278d65e3b574a4a442a94101df"
BASE_MAIN_SHA256 = "539df8c8b2d09b7334b34f9756015439d047f5a3e9a3afd36e4cd4b7a98d0058"
MANIFEST_SCHEMA = "AEGIS_TRACK_DOMAIN_MEM_A_PATCH_MANIFEST_1"
BUILD_SCHEMA = "AEGIS_TRACK_DOMAIN_MEM_A_BUILD_1"


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def load_packer():
    spec = importlib.util.spec_from_file_location(
        "track_domain_mem_a_frozen_packer", PACKER)
    if spec is None or spec.loader is None:
        raise ValueError("PACKER_IMPORT_FAILED")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return data


def verify_base(util):
    raw = BASE.read_bytes()
    if sha256(raw) != BASE_HTML_SHA256:
        raise ValueError("SOV_D_BASE_HTML_CHANGED")
    source = util.unpack(raw)
    if sha256(source.encode("utf-8")) != BASE_MAIN_SHA256:
        raise ValueError("SOV_D_BASE_MAIN_CHANGED")
    return raw, source


def read_manifest(path: Path) -> dict[str, Any]:
    data = load_json(path)
    if data.get("schema") != MANIFEST_SCHEMA:
        raise ValueError("PATCH_MANIFEST_SCHEMA_MISMATCH")
    patches = data.get("patches")
    if not isinstance(patches, list) or not patches:
        raise ValueError("NONEMPTY_REVIEWED_PATCH_MANIFEST_REQUIRED")
    for key in ("allowedChangedSymbols", "allowedAddedSymbols"):
        value = data.get(key, [])
        if not isinstance(value, list) or any(not isinstance(x, str) for x in value):
            raise ValueError(f"STRING_LIST_REQUIRED:{key}")
    return data


def local_module(relative: str) -> Path:
    path = (HERE / relative).resolve()
    if not path.is_relative_to(HERE.resolve()):
        raise ValueError("MODULE_OUTSIDE_STAGE_DIRECTORY")
    return path


def render_patch(patch: dict[str, Any]) -> tuple[str, str, dict[str, Any] | None]:
    op = patch.get("op", "replace")
    if op == "replace":
        before, after = patch.get("before"), patch.get("after")
        module_record = None
    elif op == "module":
        relative = patch.get("path")
        if not isinstance(relative, str) or not relative:
            raise ValueError("MODULE_PATH_REQUIRED")
        path = local_module(relative)
        raw = path.read_bytes()
        expected = patch.get("sha256")
        if not isinstance(expected, str) or sha256(raw) != expected:
            raise ValueError(f"MODULE_SHA256_MISMATCH:{relative}")
        text = raw.decode("utf-8")
        before = patch.get("anchor")
        placement = patch.get("placement", "after")
        if placement == "before":
            after = text.rstrip() + "\n" + before
        elif placement == "after":
            after = before + "\n" + text.rstrip()
        else:
            raise ValueError("MODULE_PLACEMENT_INVALID")
        module_record = {
            "path": relative,
            "sha256": expected,
            "bytes": len(raw),
            "placement": placement,
        }
    else:
        raise ValueError(f"PATCH_OPERATION_INVALID:{op}")
    if (not isinstance(before, str) or not before or
            not isinstance(after, str) or not after or before == after):
        raise ValueError("PATCH_REQUIRES_DISTINCT_NONEMPTY_TEXT")
    return before, after, module_record


def transform(source: str, manifest: dict[str, Any], util):
    original = source
    changes: list[dict[str, Any]] = []
    inverse: list[dict[str, Any]] = []
    modules: list[dict[str, Any]] = []

    for index, patch in enumerate(manifest["patches"]):
        if not isinstance(patch, dict):
            raise ValueError("PATCH_OBJECT_REQUIRED")
        label = patch.get("label", f"patch-{index + 1}")
        count = patch.get("count", 1)
        if not isinstance(label, str) or not label:
            raise ValueError("PATCH_LABEL_REQUIRED")
        if not isinstance(count, int) or count < 1:
            raise ValueError(f"PATCH_COUNT_INVALID:{label}")
        before, after, module_record = render_patch(patch)
        scope = patch.get("scope")
        a, b = util.scope_span(source, scope)
        section = source[a:b]
        actual = section.count(before)
        if actual != count:
            raise ValueError(
                f"PATCH_COUNT_MISMATCH:{label}:expected={count}:actual={actual}")
        next_section = section.replace(before, after)
        source = source[:a] + next_section + source[b:]
        inverse.append({
            "label": label,
            "scope": scope,
            "beforeSection": section,
            "afterSection": next_section,
        })
        changes.append({
            "label": label,
            "op": patch.get("op", "replace"),
            "scope": scope,
            "count": count,
            "beforeSha256": sha256(before.encode("utf-8")),
            "afterSha256": sha256(after.encode("utf-8")),
            "sourceLineBefore": original.count("\n", 0, original.find(before)) + 1,
        })
        if module_record is not None:
            modules.append(module_record)

    restored = source
    for undo in reversed(inverse):
        a, b = util.scope_span(restored, undo["scope"])
        if restored[a:b] != undo["afterSection"]:
            raise ValueError(f"INVERSE_SCOPE_DRIFT:{undo['label']}")
        restored = restored[:a] + undo["beforeSection"] + restored[b:]
    if restored != original:
        raise ValueError("INVERSE_NOT_BYTE_EXACT")
    return source, changes, modules


def packed_envelope(raw: bytes) -> bytes:
    """Mask mutable packed-main bytes/metadata for outer-envelope comparison."""
    match = re.search(rb'data-c55-index="13">([^<]+)', raw)
    if match is None:
        raise ValueError("PACKED_MAIN_RECORD_MISSING")
    masked = raw[:match.start(1)] + b"PACKED_MAIN_PAYLOAD" + raw[match.end(1):]
    metadata = re.search(rb"const records=(\[.*?\]);", masked, re.S)
    if metadata is None:
        raise ValueError("PACKED_METADATA_MISSING")
    records = json.loads(metadata[1])
    records[13] = {"mainRecordOnly": True}
    rendered = json.dumps(records, separators=(",", ":")).encode("utf-8")
    return masked[:metadata.start(1)] + rendered + masked[metadata.end(1):]


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--check-base", action="store_true")
    args = parser.parse_args()

    util = load_packer()
    raw, source = verify_base(util)
    if args.check_base:
        print(json.dumps({
            "baseline": BASE.name,
            "htmlSha256": BASE_HTML_SHA256,
            "mainSha256": BASE_MAIN_SHA256,
            "verified": True,
            "candidateGenerated": False,
        }, separators=(",", ":")))
        return

    manifest = read_manifest(args.manifest)
    if manifest.get("baselineHtmlSha256") != BASE_HTML_SHA256:
        raise ValueError("MANIFEST_BASE_HTML_PIN_MISMATCH")
    if manifest.get("baselineMainSha256") != BASE_MAIN_SHA256:
        raise ValueError("MANIFEST_BASE_MAIN_PIN_MISMATCH")

    candidate, changes, modules = transform(source, manifest, util)
    out = util.pack(raw, candidate)
    if util.unpack(out) != candidate:
        raise ValueError("PACKED_MAIN_READBACK_MISMATCH")
    if packed_envelope(out) != packed_envelope(raw):
        raise ValueError("OUTER_HTML_ENVELOPE_CHANGED")
    OUT.write_bytes(out)

    diff = "".join(difflib.unified_diff(
        source.splitlines(True), candidate.splitlines(True),
        fromfile=f"{BASE.name}::packed-main",
        tofile=f"{OUT.name}::packed-main",
    ))
    (HERE / "changes.diff").write_text(diff, encoding="utf-8")
    report = {
        "schema": BUILD_SCHEMA,
        "baseline": BASE.name,
        "baselineHtmlSha256": BASE_HTML_SHA256,
        "baselineMainSha256": BASE_MAIN_SHA256,
        "manifest": str(args.manifest.resolve().relative_to(ROOT.resolve())),
        "manifestSha256": sha256(args.manifest.read_bytes()),
        "output": OUT.name,
        "htmlSha256": sha256(out),
        "mainSha256": sha256(candidate.encode("utf-8")),
        "patches": changes,
        "modules": modules,
        "inverseByteExact": True,
        "outerHtmlEnvelopeByteExact": True,
        "rfPhysicsChanged": False,
        "ekfEquationsOrCoefficientsChanged": False,
        "weaponPerformanceChanged": False,
        "testCandidate": True,
        "approved": False,
        "release": False,
    }
    write_json(HERE / "BUILD.json", report)
    print(json.dumps({
        "output": OUT.name,
        "sha256": report["htmlSha256"],
        "mainSha256": report["mainSha256"],
        "patches": len(changes),
        "inverseByteExact": True,
        "outerHtmlEnvelopeByteExact": True,
    }, separators=(",", ":")))


if __name__ == "__main__":
    main()
