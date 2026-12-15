#!/usr/bin/env python3
"""Deterministically build SOV_C from the accepted byte-exact SOV_B product.

This builder intentionally owns only the integration seams.  The functional
implementation lives in ``sov_c_runtime.js`` and the reviewed, baked geometry
authority lives in ``runtime-mask.json``.  Every source seam is an exact
SOV_B anchor and therefore fails closed when the accepted baseline drifts.
"""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import json
import re
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DEFAULT_BASELINE = ROOT / "Aegis_SIM_v48_WIP_SOV_B.html"
DEFAULT_OUTPUT = ROOT / "Aegis_SIM_v48_WIP_SOV_C.html"
RUNTIME_PATH = HERE / "sov_c_runtime.js"
MASK_PATH = HERE / "runtime-mask.json"

BASELINE_SHA256 = "8b66c1da1b297e996d3cde9d4463e9a3f9862163897aa6d741e8c0477a93540e"
BASELINE_JAVASCRIPT_SHA256 = "bc9131204cc7ff8c2f1019e24b1848c25f46028b5642aa4b3f3aaec6f2071df3"
OUTPUT_NAME = "Aegis_SIM_v48_WIP_SOV_C.html"
MASK_SCHEMA = "SOV_C_OCCLUSION_MASK_1"
MASK_TOKEN = "__SOV_C_RUNTIME_MASK_JSON__"
MASK_SOURCE_IDS = (
    "ak630pf", "ak630sf", "ak630pa", "ak630sa", "basstilt1", "basstilt2",
)
RUNTIME_HELPERS = (
    "sovCProfilePatchC",
    "sovCCreateCloseInRuntimeC",
    "sovCPrepareWeaponsC",
    "sovCHasActiveCloseInC",
    "sovCRenderCloseInSnapshotC",
    "sovCRenderSyncFittingsC",
    "sovCRenderSyncCiwsC",
    "sovCRenderContractAuditC",
    "sovCDamageBoxesC",
)

PACKED_MAIN_PATTERN = re.compile(rb'(data-c55-index="13">)([^<]+)')

# Named source anchors.  verify_static.py consumes these names as part of the
# builder contract; keep them exact and specific to the accepted SOV_B bytes.
RUNTIME_INSERTION_ANCHOR = (
    "function sovHullA(x){return typeof x==='string'?x==='SOVREMENNY_956':"
    "x?.profileId==='SOVREMENNY_956'||x?.id==='SOVREMENNY_956';}"
)
PROFILE_FREEZE_ANCHOR = (
    " p.parity={baselineId:'DEFENSE_OODA_A',expectedBehavior:"
    "'EXISTING_SHIPS_UNCHANGED__SOV_NPC_MR710_SENSOR_ONLY'};\n"
    " return deepFreezeShipProfileV48Wip09(p);"
)
CLOSE_IN_FACTORY_ANCHOR = (
    'function createProfileCloseInRuntimeA(profile,navigation){if(sovHullA(profile))'
    'return [];return profile.id==="CG_52_LATE_TICONDEROGA"?'
)
PREPARE_WEAPONS_ANCHOR = (
    "r.weapons.mainGun=sovHullA(r)?sovDisabledGunA():r.weapons.gunMounts.get("
    "r.weapons.selectedGunId);if(sovHullA(r)){e.defenseE.mode='HOLD';"
    "e.context=sovDisabledCombatA(context);r.combatSystem.engagementControl.mode="
    "'MANUAL';}r.combatSystem.engagementControl.execution='OWNER_DEFENSE_AI_E';"
)
STEP_WEAPONS_ANCHOR = (
    "function stepWeaponsD(dt){\n  for(const r of physicalShipsB()){"
    "if(sovNoEquipmentA(r))continue;const e=r.weapons.executionD??prepareWeaponsD(r);"
)
SOV_RENDER_SYNC_ANCHOR = (
    "view.syncShipFittings=function(st){const q=this._sovAssetA?.nodes?.get("
    "'fregat_yaw');if(q){q.visible=!st?.radar?.fregatLostB;q.rotation.y=-"
    "(Number(st?.radar?.fregatAngleRad)||0);}};view.syncMainGunVisualWip13B1="
    "function(){};view.syncCiwsVisuals=function(){};"
)
SOV_RENDER_AUDIT_ANCHOR = (
    "nonSensorNodesParked:[...this._sovAssetA.nodes.entries()].filter(([id])=>"
    "id!=='fregat_yaw').every(([,n])=>n.quaternion.x===0&&n.quaternion.y===0&&"
    "n.quaternion.z===0),fregatPresentationOnly:Number.isFinite(this._sovAssetA."
    "nodes.get('fregat_yaw')?.rotation.y),"
)
PHYSICAL_RENDER_SNAPSHOT_ANCHOR = (
    "mountInventory:{guns:[...r.weapons.gunMounts.values()].map(g=>g.snapshot()),"
    "closeIn:r.weapons.closeIn.map(m=>({hardpointId:m.installation?.hardpointId,"
    "azRelRad:0,elRad:0,type:m.type}))},"
)
SOV_GEOMETRY_SOURCE_ANCHOR = (
    " const boxes=SOV_REG_A.hitboxes.map(sovMaterialBoxA),div=profile.damage.flood."
    "sectionDivisions;"
)
SOV_DAMAGE_BOX_ANCHOR = (
    " boxes.push(sovMaterialBoxA({name:'MR-710 Fregat-MA',oX:2.522,oY:0,hL:1.8,"
    "hW:1.8,zMin:23.771,zMax:27.171,system:'AIR_SEARCH_SENSOR',"
    "targetId:'SOV_MR710_FREGAT_MA'}));"
)

PATCH_ANCHORS = {
    "runtimeInsertion": RUNTIME_INSERTION_ANCHOR,
    "profileFreeze": PROFILE_FREEZE_ANCHOR,
    "closeInFactory": CLOSE_IN_FACTORY_ANCHOR,
    "prepareWeapons": PREPARE_WEAPONS_ANCHOR,
    "stepWeapons": STEP_WEAPONS_ANCHOR,
    "rendererSync": SOV_RENDER_SYNC_ANCHOR,
    "rendererAudit": SOV_RENDER_AUDIT_ANCHOR,
    "renderSnapshot": PHYSICAL_RENDER_SNAPSHOT_ANCHOR,
    "geometrySource": SOV_GEOMETRY_SOURCE_ANCHOR,
    "damageBoxes": SOV_DAMAGE_BOX_ANCHOR,
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def replace_count(text: str, old: str, new: str, count: int, label: str) -> str:
    actual = text.count(old)
    if actual != count:
        raise SystemExit(f"{label}: expected {count} occurrences, found {actual}")
    return text.replace(old, new)


def extract(raw: bytes) -> tuple[bytes, re.Match[bytes]]:
    matches = list(PACKED_MAIN_PATTERN.finditer(raw))
    if len(matches) != 1:
        raise SystemExit(
            f"packed main data-c55-index=13: expected 1 occurrence, found {len(matches)}"
        )
    match = matches[0]
    try:
        packed = base64.b64decode(match.group(2), validate=True)
        return gzip.decompress(packed), match
    except (ValueError, OSError) as exc:
        raise SystemExit(f"packed main decode failed: {exc}") from exc


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON constant is forbidden: {value}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key: {key}")
        out[key] = value
    return out


def load_runtime_mask(path: Path = MASK_PATH) -> tuple[dict[str, Any], str, str]:
    if not path.is_file():
        raise SystemExit(f"SOV_C runtime mask missing: {path}")
    try:
        mask = json.loads(
            path.read_text(encoding="utf-8"),
            parse_constant=_reject_json_constant,
            object_pairs_hook=_unique_object,
        )
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(f"SOV_C runtime mask invalid: {exc}") from exc
    if not isinstance(mask, dict) or mask.get("schema") != MASK_SCHEMA:
        raise SystemExit(f"SOV_C runtime mask schema must be {MASK_SCHEMA}")
    grid = mask.get("grid")
    if not isinstance(grid, dict):
        raise SystemExit("SOV_C runtime mask grid missing")
    azimuth = grid.get("azimuth") if isinstance(grid.get("azimuth"), dict) else {}
    elevation = grid.get("elevation") if isinstance(grid.get("elevation"), dict) else {}
    azimuth_step = grid.get("azimuthStepDeg", azimuth.get("stepDeg"))
    elevation_step = grid.get("elevationStepDeg", elevation.get("stepDeg"))
    if azimuth_step != 1 or elevation_step != 1:
        raise SystemExit("SOV_C runtime mask must use the reviewed 1 degree grid")
    sources = mask.get("sources")
    if not isinstance(sources, dict):
        raise SystemExit("SOV_C runtime mask sources missing")
    missing = [source_id for source_id in MASK_SOURCE_IDS if source_id not in sources]
    if missing:
        raise SystemExit(f"SOV_C runtime mask sources missing: {','.join(missing)}")
    canonical = json.dumps(
        mask, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False
    )
    return mask, canonical, sha256(canonical.encode("ascii"))


def _validate_runtime_helpers(runtime: str) -> None:
    for name in RUNTIME_HELPERS:
        count = len(re.findall(rf"function\s+{re.escape(name)}\s*\(", runtime))
        if count != 1:
            raise SystemExit(
                f"SOV_C runtime helper {name}: expected 1 function declaration, found {count}"
            )
    token_count = runtime.count(MASK_TOKEN)
    if token_count != 1:
        raise SystemExit(
            f"sov_c_runtime.js mask token: expected 1 occurrence, found {token_count}"
        )


def runtime_bundle() -> tuple[str, dict[str, str]]:
    if not RUNTIME_PATH.is_file():
        raise SystemExit(f"SOV_C runtime missing: {RUNTIME_PATH}")
    runtime = RUNTIME_PATH.read_text(encoding="utf-8").rstrip()
    if not runtime:
        raise SystemExit("SOV_C runtime is empty")
    _validate_runtime_helpers(runtime)
    _, canonical_mask, mask_sha = load_runtime_mask()
    bundle = runtime.replace(MASK_TOKEN, canonical_mask)
    return bundle, {
        "runtimeSha256": sha256(runtime.encode("utf-8")),
        "maskCanonicalSha256": mask_sha,
        "bundleSha256": sha256(bundle.encode("utf-8")),
    }


def patch_profile(text: str) -> str:
    replacement = (
        " p.parity={baselineId:'DEFENSE_OODA_A',expectedBehavior:"
        "'EXISTING_SHIPS_UNCHANGED__SOV_NPC_MR710_SENSOR_ONLY'};\n"
        " sovCProfilePatchC(p,R);\n"
        " return deepFreezeShipProfileV48Wip09(p);"
    )
    return replace_count(text, PROFILE_FREEZE_ANCHOR, replacement, 1, "SOV_C profile seam")


def patch_dispatch(text: str) -> str:
    text = replace_count(
        text,
        CLOSE_IN_FACTORY_ANCHOR,
        'function createProfileCloseInRuntimeA(profile,navigation){if(sovHullA(profile))'
        'return sovCCreateCloseInRuntimeC(profile,navigation);return profile.id==="CG_52_LATE_TICONDEROGA"?',
        1,
        "SOV_C close-in runtime factory",
    )
    text = replace_count(
        text,
        PREPARE_WEAPONS_ANCHOR,
        "r.weapons.mainGun=sovHullA(r)?sovDisabledGunA():r.weapons.gunMounts.get("
        "r.weapons.selectedGunId);if(sovHullA(r)){e.context=sovCPrepareWeaponsC("
        "r,e,context);r.combatSystem.engagementControl.mode='MANUAL';}"
        "r.combatSystem.engagementControl.execution='OWNER_DEFENSE_AI_E';",
        1,
        "SOV_C weapon preparation dispatch",
    )
    text = replace_count(
        text,
        STEP_WEAPONS_ANCHOR,
        "function stepWeaponsD(dt){\n  for(const r of physicalShipsB()){"
        "if(sovNoEquipmentA(r)&&!sovCHasActiveCloseInC(r))continue;"
        "const e=r.weapons.executionD??prepareWeaponsD(r);",
        1,
        "SOV_C fixed-step weapon dispatch",
    )
    return text


def patch_damage_geometry(text: str) -> str:
    # These twelve source boxes describe the formerly inactive yaw/pitch shells.
    # Functional boxes supplied by sovCDamageBoxesC replace them so a hit is not
    # counted once as generic STRUCTURE and again as installed equipment.
    text = replace_count(
        text,
        SOV_GEOMETRY_SOURCE_ANCHOR,
        " const boxes=SOV_REG_A.hitboxes.filter(b=>!/^비활성 (?:ak630pf|ak630sf|"
        "ak630pa|ak630sa|basstilt1|basstilt2)\\./.test(b.name)).map("
        "sovMaterialBoxA),div=profile.damage.flood.sectionDivisions;",
        1,
        "SOV_C functional assembly source-box replacement",
    )
    return replace_count(
        text,
        SOV_DAMAGE_BOX_ANCHOR,
        SOV_DAMAGE_BOX_ANCHOR
        + "\n boxes.push(...sovCDamageBoxesC().map(sovMaterialBoxA));",
        1,
        "SOV_C functional equipment damage boxes",
    )


def patch_renderer(text: str) -> str:
    text = replace_count(
        text,
        PHYSICAL_RENDER_SNAPSHOT_ANCHOR,
        PHYSICAL_RENDER_SNAPSHOT_ANCHOR
        + "\n    ...(sovHullA(r)?{sovCiwsC:sovCRenderCloseInSnapshotC(r)}:{}),",
        1,
        "SOV_C read-only presentation snapshot",
    )
    text = replace_count(
        text,
        SOV_RENDER_SYNC_ANCHOR,
        "view.syncShipFittings=function(st){sovCRenderSyncFittingsC(this,st);};"
        "view.syncMainGunVisualWip13B1=function(){};"
        "view.syncCiwsVisuals=function(st){sovCRenderSyncCiwsC(this,st);};",
        1,
        "SOV_C renderer adapters",
    )
    return replace_count(
        text,
        SOV_RENDER_AUDIT_ANCHOR,
        "...sovCRenderContractAuditC(this),",
        1,
        "SOV_C renderer contract audit",
    )


def patch(text: str, *, bundle: str | None = None) -> str:
    if bundle is None:
        bundle, _ = runtime_bundle()
    text = replace_count(
        text,
        RUNTIME_INSERTION_ANCHOR,
        bundle + "\n\n" + RUNTIME_INSERTION_ANCHOR,
        1,
        "SOV_C runtime insertion",
    )
    text = patch_profile(text)
    text = patch_dispatch(text)
    text = patch_damage_geometry(text)
    text = patch_renderer(text)
    return text


def build_bytes(raw: bytes) -> tuple[bytes, bytes, dict[str, Any]]:
    baseline_sha = sha256(raw)
    if baseline_sha != BASELINE_SHA256:
        raise SystemExit(
            f"SOV_C baseline SHA mismatch: expected {BASELINE_SHA256}, found {baseline_sha}"
        )
    js_raw, packed = extract(raw)
    javascript_sha = sha256(js_raw)
    if javascript_sha != BASELINE_JAVASCRIPT_SHA256:
        raise SystemExit(
            "SOV_C baseline packed-JS SHA mismatch: "
            f"expected {BASELINE_JAVASCRIPT_SHA256}, found {javascript_sha}"
        )
    try:
        baseline_js = js_raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SystemExit(f"SOV_C baseline packed JS is not UTF-8: {exc}") from exc
    bundle, input_hashes = runtime_bundle()
    candidate_js = patch(baseline_js, bundle=bundle).encode("utf-8")
    blob = base64.b64encode(gzip.compress(candidate_js, compresslevel=9, mtime=0))
    output = raw[:packed.start(2)] + blob + raw[packed.end(2):]
    metadata: dict[str, Any] = {
        "baselineHtmlSha256": baseline_sha,
        "baselineJavascriptSha256": javascript_sha,
        "candidateJavascriptSha256": sha256(candidate_js),
        "candidateHtmlSha256": sha256(output),
        "candidateHtmlBytes": len(output),
        **input_hashes,
    }
    return output, candidate_js, metadata


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path, nargs="?", default=DEFAULT_BASELINE)
    parser.add_argument("output", type=Path, nargs="?", default=DEFAULT_OUTPUT)
    parser.add_argument("--js-output", type=Path)
    args = parser.parse_args()
    if args.baseline.resolve() == args.output.resolve():
        raise SystemExit("SOV_C output must not overwrite the SOV_B baseline")
    if args.output.name != OUTPUT_NAME:
        raise SystemExit(f"SOV_C output filename must be {OUTPUT_NAME}")
    raw = args.baseline.read_bytes()
    output, candidate_js, metadata = build_bytes(raw)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(output)
    if args.js_output:
        args.js_output.parent.mkdir(parents=True, exist_ok=True)
        args.js_output.write_bytes(candidate_js)
    for key, value in metadata.items():
        print(f"{key}={value}")


if __name__ == "__main__":
    main()
