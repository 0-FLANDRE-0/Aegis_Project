#!/usr/bin/env python3
"""Deterministically build SOV_D from the accepted byte-exact SOV_C product.

The builder owns integration seams only.  Physics/runtime declarations live in
``sov_d_common_core.js`` and ``sov_d_runtime.js``; geometry and render assets
are reviewed offline artifacts.  Every edit below is an exact SOV_C anchor and
fails closed if the pinned source drifts.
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
DEFAULT_BASELINE = ROOT / "Aegis_SIM_v48_WIP_SOV_C.html"
DEFAULT_OUTPUT = ROOT / "Aegis_SIM_v48_WIP_SOV_D.html"
RUNTIME_PATH = HERE / "sov_d_runtime.js"
COMMON_PATH = HERE / "sov_d_common_core.js"
MASK_PATH = HERE / "geometry" / "runtime-mask.json"
ASSET_DIR = HERE / "assets"
ASSET_MANIFEST_PATH = ASSET_DIR / "manifest.json"

BASELINE_SHA256 = "46790e9d4677eb8980f1a86ff7525d0807ff072a1ab2537ac710395c3789bd33"
BASELINE_JAVASCRIPT_SHA256 = "797e34f1da5c6dcef6ab8bbbfccf0b79e1c75b2d48eaa6ebf052604873a99720"
OUTPUT_NAME = "Aegis_SIM_v48_WIP_SOV_D.html"
MASK_SCHEMA = "SOV_D_M22_OCCLUSION_MASK_1"
MASK_TOKEN = "__SOV_D_RUNTIME_MASK_JSON__"
MASK_SOURCE_IDS = tuple([f"orekh{i}" for i in range(1, 7)] + ["shtila", "shtilf"])

ASSET_SCRIPTS = (
    ("sov-d-9m38-meta", "9m38-meta.json.gz"),
    ("sov-d-9m38-geometry", "9m38-geometry.bin.gz"),
    ("sov-d-9m38-textures", "9m38-textures.json.gz"),
)

RUNTIME_HELPERS = (
    "sovDProfilePatchD", "sovDDamageBoxesD", "sovDPrepareWeaponsD",
    "sovDHasActiveM22D", "sovDWeaponCommandD", "sovDStepD",
    "sovDSnapshotD", "sovDRenderSnapshotD", "sovDExportStateD",
    "sovDValidateSavedStateD", "sovDRestoreStateD",
)
COMMON_HELPERS = (
    "sovDM22NavProfileD", "sovDM22LoftProfileD",
    "sovDM22SixDofProfileD", "sovDM22FuzeProfileD",
    "sovDM22WarheadProfileD", "sovDM22MissileProfileD",
    "sovDWeaponLinkProviderD", "sovDSarhProviderD",
    "sovDGuidanceAllowsApnD", "sovDGuidanceAllowsZemD",
    "sovDTerminalAuthorityD", "sovDMissileRenderClassD",
    "sovDM22SeaClearanceRateGuardD",
)

PRESENTATION_HELPERS = r"""
async function sovDReadEmbeddedRenderAssetD(id,json=true){
 const node=document.getElementById(id);if(!node)throw Error('SOV_D_9M38_EMBEDDED_ASSET_MISSING:'+id);
 const encoded=node.textContent.trim(),compressed=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));
 if(typeof DecompressionStream!=='function')throw Error('SOV_D_9M38_GZIP_DECODER_UNAVAILABLE');
 const buffer=await new Response(new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
 return json?JSON.parse(new TextDecoder().decode(buffer)):buffer;
}
const [SOV_D_9M38_RENDER_META_D,SOV_D_9M38_RENDER_GEOMETRY_D,SOV_D_9M38_RENDER_TEXTURES_D]=await Promise.all([
 sovDReadEmbeddedRenderAssetD('sov-d-9m38-meta',true),
 sovDReadEmbeddedRenderAssetD('sov-d-9m38-geometry',false),
 sovDReadEmbeddedRenderAssetD('sov-d-9m38-textures',true)
]);
if(SOV_D_9M38_RENDER_META_D.schema!=='AEGIS_9M38_RENDER_ASSET_D_1'||SOV_D_9M38_RENDER_META_D.profileId!=='9M38_URAGAN_EARLY_SIM'||SOV_D_9M38_RENDER_META_D.presentationOnly!==true)throw Error('SOV_D_9M38_RENDER_ASSET_CONTRACT');
Object.freeze(SOV_D_9M38_RENDER_TEXTURES_D);Object.freeze(SOV_D_9M38_RENDER_META_D);

function sovDBuild9M38RenderMeshD(view,lengthM,diameterM,profileId){
 if(String(profileId)!=='9M38_URAGAN_EARLY_SIM')return null;
 const T=view.THREE,meta=SOV_D_9M38_RENDER_META_D,layout=meta.geometryLayout,source=SOV_D_9M38_RENDER_GEOMETRY_D;
 const attr=(name,ArrayType)=>{const q=layout[name],raw=new ArrayType(source,q.byteOffset,q.count*q.itemSize),copy=ArrayType.from(raw);return new T.BufferAttribute(copy,q.itemSize);};
 const geometry=new T.BufferGeometry();geometry.setAttribute('position',attr('position',Float32Array));geometry.setAttribute('normal',attr('normal',Float32Array));geometry.setAttribute('uv',attr('uv',Float32Array));geometry.setAttribute('uv1',geometry.getAttribute('uv').clone());if(layout.tangent)geometry.setAttribute('tangent',attr('tangent',Float32Array));geometry.setIndex(attr('index',Uint16Array));
 const displayLengthM=Math.max(.20,Number(lengthM)||Number(meta.targetLengthM)||5.5),scale=displayLengthM/Number(meta.measuredLengthM);geometry.scale(scale,scale,scale);geometry.rotateZ(Math.PI*.5);geometry.computeBoundingBox();geometry.computeBoundingSphere();
 const byRole=new Map(SOV_D_9M38_RENDER_TEXTURES_D.map(q=>[q.role,q])),loader=new T.TextureLoader(),load=role=>{const q=byRole.get(role);if(!q)return null;const tex=loader.load(q.uri);tex.flipY=false;tex.name='SOV_D_9M38_'+role;if(role==='baseColor')tex.colorSpace=T.SRGBColorSpace;return tex;},base=load('baseColor'),normal=load('normal'),mro=load('metallicRoughnessOcclusion');
 const material=new T.MeshStandardMaterial({color:0xffffff,map:base,normalMap:normal,roughness:Number(meta.material.roughnessFactor),metalness:Number(meta.material.metallicFactor),roughnessMap:mro,metalnessMap:mro,aoMap:mro,aoMapIntensity:1,side:meta.material.doubleSided?T.DoubleSide:T.FrontSide}),mesh=new T.Mesh(geometry,material);mesh.name='SOV_D_9M38_CC_BY_RENDER_MESH';mesh.castShadow=true;
 const root=new T.Group();root.name='SOV_D_9M38_PRESENTATION_ONLY';root.add(mesh);root.userData={kind:'M22',profileId:String(profileId),geometryProfileId:meta.schema,lengthM:displayLengthM,diameterM:Number(diameterM)||.4,canonicalEnvelope:{minY:-displayLengthM*.5,maxY:displayLengthM*.5,bodyDiameterM:Number(diameterM)||.4},presentationOnly:true,physicsFeedback:false,sourceSha256:meta.source.sha256,license:meta.source.license,attribution:meta.source.title+' by '+meta.source.author+' ('+meta.source.platform+')'};
 geometry.addEventListener('dispose',()=>{base?.dispose();normal?.dispose();mro?.dispose();});return root;
}
function sovDSetRenderAxisD(view,node,angle){
 if(!node||!Number.isFinite(angle))return false;let axis=node.userData.sovDAxisVector;
 if(!axis){const source=node.userData.sourceAxis;if(!Array.isArray(source)||source.length!==3)return false;axis=new view.THREE.Vector3(source[0],source[1],source[2]).normalize();node.userData.sovDAxisVector=axis;}
 node.quaternion.setFromAxisAngle(axis,angle);return true;
}
function sovDRenderSyncFittingsD(view,st){
 const dto=st?.sovM22D,nodes=view?._sovAssetA?.nodes;if(!dto||!nodes)return;
 for(const q of dto.launchers??[]){const yaw=nodes.get(q.nodeId+'_yaw'),pitch=nodes.get(q.nodeId+'_pitch'),delta=angNorm((Number(q.restAzRad)||0)-(Number(q.bodyYawRad)||0));sovDSetRenderAxisD(view,yaw,delta);sovDSetRenderAxisD(view,pitch,Number(q.elevationRad)||0);}
 // The v9.1 3R90/OP-3 source hierarchy has a yaw joint only.  Do not invent a
 // renderer pitch joint; elevation remains a fixed-step simulation state.
 for(const q of dto.directors??[]){const yaw=nodes.get(q.nodeId+'_yaw'),delta=angNorm((Number(q.restAzRad)||0)-(Number(q.bodyYawRad)||0));sovDSetRenderAxisD(view,yaw,delta);}
}
function sovDRenderContractAuditD(view){
 const nodes=view?._sovAssetA?.nodes,launcherIds=['shtilf','shtila'],directorIds=[1,2,3,4,5,6].map(i=>'orekh'+i),active=new Set(['fregat_yaw',...launcherIds.flatMap(id=>[id+'_yaw',id+'_pitch']),...directorIds.map(id=>id+'_yaw'),...(typeof SOV_C_MOUNTS==='undefined'?[]:SOV_C_MOUNTS.flatMap(q=>[q.nodeId+'_yaw',q.nodeId+'_pitch'])),...(typeof SOV_C_DIRECTORS==='undefined'?[]:SOV_C_DIRECTORS.flatMap(q=>[q.nodeId+'_yaw',q.nodeId+'_pitch']))]),rows=[...(nodes?.entries?.()??[])],finite=rows.filter(([id])=>active.has(id)).every(([,n])=>[n.quaternion.x,n.quaternion.y,n.quaternion.z,n.quaternion.w].every(Number.isFinite)),parked=rows.filter(([id])=>!active.has(id)).every(([,n])=>n.quaternion.x===0&&n.quaternion.y===0&&n.quaternion.z===0);
 return {m22ReadOnly:view?.shipRoot?.userData?.physicsFeedback===false,m22LauncherNodes:launcherIds.every(id=>nodes?.has(id+'_yaw')&&nodes?.has(id+'_pitch')),mr90Nodes:directorIds.every(id=>nodes?.has(id+'_yaw')),activeJointPoseFinite:finite,nonSensorNodesParked:parked};
}
""".strip()

PACKED_MAIN_PATTERN = re.compile(rb'(data-c55-index="13">)([^<]+)')
PACKED_MAIN_OPEN_PATTERN = re.compile(
    rb'<script\b[^>]*\bdata-c55-index="13"[^>]*>')


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def replace_count(text: str, old: str, new: str, count: int, label: str) -> str:
    actual = text.count(old)
    if actual != count:
        raise SystemExit(f"{label}: expected {count} occurrences, found {actual}")
    return text.replace(old, new)


NATIVE_DIAGNOSTIC_SOURCE_ANCHOR = ' const source="function missileThrustN(m){'


def replace_live_count(text: str, old: str, new: str, count: int,
                       label: str) -> str:
    """Replace executable product code without rewriting the archived ENV capsule.

    The accepted product embeds a quoted copy of its historical missile engine for
    isolated ENV diagnostics.  SOV_D is not registered inside that capsule, and a
    module-lexical SOV_D helper must never be injected into its ``new Function``
    source.  All live product copies precede this unique anchor.
    """
    cut = text.find(NATIVE_DIAGNOSTIC_SOURCE_ANCHOR)
    if cut < 0:
        raise SystemExit(f"{label}: native diagnostic source anchor missing")
    head = replace_count(text[:cut], old, new, count, label)
    return head + text[cut:]


def extract(raw: bytes) -> tuple[bytes, re.Match[bytes]]:
    rows = list(PACKED_MAIN_PATTERN.finditer(raw))
    if len(rows) != 1:
        raise SystemExit(f"packed main data-c55-index=13: expected 1, found {len(rows)}")
    row = rows[0]
    try:
        return gzip.decompress(base64.b64decode(row.group(2), validate=True)), row
    except (ValueError, OSError) as exc:
        raise SystemExit(f"packed main decode failed: {exc}") from exc


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON constant forbidden: {value}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key: {key}")
        out[key] = value
    return out


def load_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"),
                          parse_constant=_reject_constant,
                          object_pairs_hook=_unique_object)
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(f"invalid JSON {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise SystemExit(f"JSON root must be an object: {path}")
    return data


def load_runtime_mask() -> tuple[str, str]:
    if not MASK_PATH.is_file():
        raise SystemExit(f"SOV_D runtime mask missing: {MASK_PATH}")
    mask = load_json(MASK_PATH)
    if (mask.get("schema") != MASK_SCHEMA or
            mask.get("status") != "GENERATED_RUNTIME_LOOKUP_DATA"):
        raise SystemExit(
            f"runtime mask must be {MASK_SCHEMA}/GENERATED_RUNTIME_LOOKUP_DATA")
    grid = mask.get("grid") if isinstance(mask.get("grid"), dict) else {}
    az = grid.get("azimuth") if isinstance(grid.get("azimuth"), dict) else {}
    el = grid.get("elevation") if isinstance(grid.get("elevation"), dict) else {}
    if (az.get("count"), az.get("stepDeg"), el.get("count"), el.get("minDeg"), el.get("stepDeg")) != (360, 1, 111, -20, 1):
        raise SystemExit("SOV_D runtime mask grid is not the reviewed 1-degree grid")
    sources = mask.get("sources")
    if not isinstance(sources, dict) or any(key not in sources for key in MASK_SOURCE_IDS):
        raise SystemExit("SOV_D runtime mask source set incomplete")
    canonical = json.dumps(mask, ensure_ascii=True, sort_keys=True,
                           separators=(",", ":"), allow_nan=False)
    return canonical, sha256(canonical.encode("ascii"))


def load_assets() -> tuple[dict[str, str], dict[str, Any]]:
    manifest = load_json(ASSET_MANIFEST_PATH)
    if manifest.get("schema") != "AEGIS_9M38_RENDER_ASSET_MANIFEST_D_1":
        raise SystemExit("SOV_D 9M38 asset manifest schema mismatch")
    expected = manifest.get("artifacts")
    if not isinstance(expected, dict):
        raise SystemExit("SOV_D 9M38 artifact manifest missing")
    encoded: dict[str, str] = {}
    actual: dict[str, dict[str, Any]] = {}
    for element_id, filename in ASSET_SCRIPTS:
        path = ASSET_DIR / filename
        if not path.is_file():
            raise SystemExit(f"SOV_D render artifact missing: {path}")
        raw = path.read_bytes()
        row = {"bytes": len(raw), "sha256": sha256(raw)}
        if expected.get(filename) != row:
            raise SystemExit(f"SOV_D render artifact mismatch: {filename}")
        encoded[element_id] = base64.b64encode(raw).decode("ascii")
        actual[filename] = row
    return encoded, {"manifestSha256": sha256(ASSET_MANIFEST_PATH.read_bytes()),
                     "artifacts": actual}


def _validate_helpers(source: str, names: tuple[str, ...], label: str) -> None:
    for name in names:
        count = len(re.findall(rf"function\s+{re.escape(name)}\s*\(", source))
        if count != 1:
            raise SystemExit(f"{label} helper {name}: expected 1 declaration, found {count}")


def source_bundle() -> tuple[str, dict[str, Any]]:
    if not RUNTIME_PATH.is_file() or not COMMON_PATH.is_file():
        raise SystemExit("SOV_D runtime/common source missing")
    runtime = RUNTIME_PATH.read_text(encoding="utf-8").rstrip()
    common = COMMON_PATH.read_text(encoding="utf-8").rstrip()
    _validate_helpers(runtime, RUNTIME_HELPERS, "runtime")
    _validate_helpers(common, COMMON_HELPERS, "common")
    if runtime.count(MASK_TOKEN) != 2:
        raise SystemExit(f"runtime mask token: expected 2, found {runtime.count(MASK_TOKEN)}")
    canonical, mask_sha = load_runtime_mask()
    runtime = runtime.replace(MASK_TOKEN, canonical)
    if " maxLifeS:65,defaultSalvoPerTarget:2," not in runtime:
        raise SystemExit("SOV_D runtime/common max-life authority is not 65 s")
    # SARH_CAPTURE means exactly that: a DL/range cue cannot grant terminal
    # precision authority before a physical SARH RF EKF capture.
    if "inTerminal:captureRequired?sarhCaptured:(finite&&rangeKm<=term)" not in common:
        raise SystemExit("SOV_D common core lacks capture-only terminal authority")
    if "provider.profileId==='M22_MR90_SARH_D'?sovDM22SarhRfProfileD(legacyProfile):null" not in common:
        raise SystemExit("SOV_D immutable 3R90/OP-3 SARH profile mapping missing")
    bundle = common + "\n\n" + PRESENTATION_HELPERS + "\n\n" + runtime
    return bundle, {
        "commonCoreSha256": sha256(common.encode()),
        "runtimeSha256": sha256(RUNTIME_PATH.read_bytes()),
        "maskCanonicalSha256": mask_sha,
        "bundleSha256": sha256(bundle.encode()),
    }


RUNTIME_INSERTION_ANCHOR = (
    "function sovHullA(x){return typeof x==='string'?x==='SOVREMENNY_956':"
    "x?.profileId==='SOVREMENNY_956'||x?.id==='SOVREMENNY_956';}"
)


def patch_profile_registries(text: str) -> str:
    text = replace_count(
        text, "const SAM_NAV_B1_PROFILES=Object.freeze({\n    SM2MR_INS_B1:",
        "const SAM_NAV_B1_PROFILES=Object.freeze({\n    M22_9M38_INS_D:sovDM22NavProfileD(),\n    SM2MR_INS_B1:",
        1, "SOV_D navigation profile registry")
    text = replace_count(
        text, "const WEAPON_LINK_B3_BINDINGS=Object.freeze({\n    SM2MR_INS_B1:",
        "const WEAPON_LINK_B3_BINDINGS=Object.freeze({\n    M22_9M38_INS_D:'STANDARD_INS_LINK_B3',\n    SM2MR_INS_B1:",
        1, "SOV_D weapon-link binding")
    text = replace_count(
        text, "const SAM_LOFT_PROFILE_REGISTRY = Object.freeze({\n    ESSM_BLK2_ADAPTIVE_LAUNCH_LOFT:",
        "const SAM_LOFT_PROFILE_REGISTRY = Object.freeze({\n    M22_9M38_RAIL_DIRECT_D:sovDM22LoftProfileD(),\n    ESSM_BLK2_ADAPTIVE_LAUNCH_LOFT:",
        1, "SOV_D direct rail profile registry")
    text = replace_count(
        text, "const SAM_6DOF_LITE_REGISTRY = Object.freeze({\n    SM2MR_BLKIIIA_6DOF_LITE:",
        "const SAM_6DOF_LITE_REGISTRY = Object.freeze({\n    M22_9M38_6DOF_LITE_D:sovDM22SixDofProfileD(),\n    SM2MR_BLKIIIA_6DOF_LITE:",
        1, "SOV_D six-DOF profile registry")
    return replace_count(
        text, "const SAM_MISSILE_PROFILES = {\n    SM2MR_BLKIIIA_SIM:",
        "const SAM_MISSILE_PROFILES = {\n    '9M38_URAGAN_EARLY_SIM':sovDM22MissileProfileD(),\n    SM2MR_BLKIIIA_SIM:",
        1, "SOV_D missile profile registry")


def patch_owner_adapters(text: str) -> str:
    anchor = "return {defenseDecisionInputA1:defenseDecisionInputSnapshotA1,"
    replacement = (
        "return {"
        "initializeCommonSamD:(m,profileId)=>initializeMissileV1(m,profileId),"
        "stepCommonSamD:dt=>{for(const m of missiles){if(m.dead)continue;"
        "const prev={x:m.x,y:m.y,z:m.z};updateMissile(m,dt);"
        "navalMissileContactD(m,prev);}},"
        "defenseDecisionInputA1:defenseDecisionInputSnapshotA1,"
    )
    return replace_count(text, anchor, replacement, 1,
                         "SOV_D owner-lexical narrow common-SAM adapter")


def patch_track_alias_bridge(text: str) -> str:
    """Expose only the accepted TRACK-C observed-state alias contract.

    The D runtime never receives the track store, truth entities, or a generic
    mutation primitive.  It may ask TRACK-C to decide a unique observed-track
    reacquisition and then invoke the already-approved engagement-memory
    transfer operation.
    """
    old = "  return {initializeCommonSamD:"
    new = (
        "  const trackAliasD=Object.freeze({schema:'AEGIS_ACCEPTED_TRACK_ALIAS_BRIDGE_D_1',"
        "maxLostAgeS:WIP118_KILL_ASSESSMENT_POLICY.lostAliasMaxS,"
        "observedState:tr=>{const q=wip118TrackStateSI(tr);return q?{x:q.x,y:q.y,z:q.z,vx:q.vx,vy:q.vy,vz:q.vz}:null;},"
        "covariance:tr=>{const q=trackCovarianceMetrics(tr);return {posSigmaM:q.posSigmaM,altSigmaM:q.altSigmaM,velSigmaMps:q.velSigmaMps};},"
        "decide:(candidates,newId,tr)=>trackCAliasDecisionC(candidates,newId,tr,tracks,wip118TrackStateSI),"
        "transferAccepted:(oldId,newId)=>wip121TransferEngagementMemory(oldId,newId),"
        "truthUsed:false});\n"
        "  return {trackAliasD,initializeCommonSamD:"
    )
    return replace_count(text, old, new, 1,
                         "SOV_D accepted owner-local track-alias bridge")


def patch_sov_dispatch(text: str) -> str:
    text = replace_count(
        text, " sovCProfilePatchC(p,R);\n return deepFreezeShipProfileV48Wip09(p);",
        " sovCProfilePatchC(p,R);\n sovDProfilePatchD(p,R);\n return deepFreezeShipProfileV48Wip09(p);",
        1, "SOV_D profile overlay")
    text = replace_count(
        text,
        "function sovCCreateCloseInRuntimeC(profile,navigation){if(profile?.revision!=='SOV_C_AK630_MR123_1')return [];",
        "function sovCCreateCloseInRuntimeC(profile,navigation){const _sovCloseInC=profile?.weapons?.closeIn;if(_sovCloseInC?.builderId!=='SOV_AK630_MR123_C'||!['AK630_PF','AK630_PA','AK630_SF','AK630_SA'].every(id=>_sovCloseInC.mounts?.[id]&&profile?.geometry?.hardpoints?.[id]?.installed===true))return [];",
        1, "SOV_C capability-compatible close-in factory")
    text = replace_count(
        text,
        "function sovCHasActiveCloseInC(r){return !!r&&sovHullA(r)&&resolveShipProfile(r.profileId)?.revision==='SOV_C_AK630_MR123_1'&&r.weapons?.closeIn?.length===4;}",
        "function sovCHasActiveCloseInC(r){const p=r&&resolveShipProfile(r.profileId),c=p?.weapons?.closeIn;return !!r&&sovHullA(r)&&c?.builderId==='SOV_AK630_MR123_C'&&['AK630_PF','AK630_PA','AK630_SF','AK630_SA'].every(id=>c.mounts?.[id]&&p?.geometry?.hardpoints?.[id]?.installed===true)&&r.weapons?.closeIn?.length===4;}",
        1, "SOV_C capability-compatible active gate")
    text = replace_count(
        text,
        "r.combatSystem.fireControl.spg62Servo={mounts:r.context.profile.geometry.hardpoints.spg62.map(q=>",
        "r.combatSystem.fireControl.spg62Servo={mounts:(r.context.profile.geometry.hardpoints.spg62??[]).map(q=>",
        1, "SOV_D null-safe SPG-62 mount list")
    old = ("r.weapons.mainGun=sovHullA(r)?sovDisabledGunA():r.weapons.gunMounts.get("
           "r.weapons.selectedGunId);if(sovHullA(r)){e.context=sovCPrepareWeaponsC(r,e,context);"
           "r.combatSystem.engagementControl.mode='MANUAL';}"
           "r.combatSystem.engagementControl.execution='OWNER_DEFENSE_AI_E';")
    new = ("r.weapons.mainGun=sovHullA(r)?sovDisabledGunA():r.weapons.gunMounts.get("
           "r.weapons.selectedGunId);if(sovHullA(r)){e.context=sovDPrepareWeaponsD(r,e,context);"
           "r.combatSystem.engagementControl.mode='MANUAL';}"
           "r.combatSystem.engagementControl.execution='OWNER_DEFENSE_AI_E';")
    text = replace_count(text, old, new, 1, "SOV_D weapon preparation")
    old = ("function stepWeaponsD(dt){\n  for(const r of physicalShipsB()){"
           "if(sovNoEquipmentA(r)&&!sovCHasActiveCloseInC(r))continue;"
           "const e=r.weapons.executionD??prepareWeaponsD(r);")
    new = ("function stepWeaponsD(dt){\n  for(const r of physicalShipsB()){"
           "if(sovNoEquipmentA(r)&&!sovCHasActiveCloseInC(r)&&!sovDHasActiveM22D(r))continue;"
           "const e=r.weapons.executionD??prepareWeaponsD(r);")
    text = replace_count(text, old, new, 1, "SOV_D fixed-step dispatch")
    old = ("function weaponCommandD(shipId,command={}){if(sovHullA("
           "ENGAGEMENT_RUNTIME.ships.get(String(shipId))))return {ok:false,reason:'NO_WEAPONS_INSTALLED'};")
    new = ("function weaponCommandD(shipId,command={}){if(sovHullA("
           "ENGAGEMENT_RUNTIME.ships.get(String(shipId))))return sovDWeaponCommandD(shipId,command);")
    return replace_count(text, old, new, 1, "SOV_D command dispatch")


def patch_damage_and_snapshot(text: str) -> str:
    text = replace_count(
        text, " boxes.push(...sovCDamageBoxesC().map(sovMaterialBoxA));",
        " boxes.push(...sovCDamageBoxesC().map(sovMaterialBoxA));\n"
        " boxes.push(...sovDDamageBoxesD().map(sovMaterialBoxA));",
        1, "SOV_D functional damage boxes")
    text = replace_count(
        text, "...(sovHullA(r)?{sovCiwsC:sovCRenderCloseInSnapshotC(r)}:{}),",
        "...(sovHullA(r)?{sovCiwsC:sovCRenderCloseInSnapshotC(r),"
        "sovM22D:sovDRenderSnapshotD(r)}:{}),",
        1, "SOV_D read-only physical render snapshot")
    text = replace_count(
        text,
        "view.syncShipFittings=function(st){sovCRenderSyncFittingsC(this,st);};view.syncMainGunVisualWip13B1=function(){};view.syncCiwsVisuals=function(st){sovCRenderSyncCiwsC(this,st);};",
        "view.syncShipFittings=function(st){sovCRenderSyncFittingsC(this,st);sovDRenderSyncFittingsD(this,st);};view.syncMainGunVisualWip13B1=function(){};view.syncCiwsVisuals=function(st){sovCRenderSyncCiwsC(this,st);};",
        1, "SOV_D renderer read-only fitting sync")
    return replace_count(text, "...sovCRenderContractAuditC(this),",
                         "...sovCRenderContractAuditC(this),...sovDRenderContractAuditD(this),",
                         1, "SOV_D renderer contract audit")


def patch_save(text: str) -> str:
    text = replace_count(
        text,
        " harpoon:{schema:'MK141_INVENTORY_A1',selectedTubeId:r.weapons.harpoon.selectedTubeId,tubes:r.weapons.harpoon.tubes.map(t=>({id:t.id,loaded:t.loaded}))}};}",
        " harpoon:{schema:'MK141_INVENTORY_A1',selectedTubeId:r.weapons.harpoon.selectedTubeId,tubes:r.weapons.harpoon.tubes.map(t=>({id:t.id,loaded:t.loaded}))},m22:sovDHasActiveM22D(r)?sovDExportStateD(r):null};}",
        1, "SOV_D optional save export")
    text = replace_count(
        text, " harpoonValidateA(q,errors,r.weapons.harpoon.tubes);\n}",
        " harpoonValidateA(q,errors,r.weapons.harpoon.tubes);\n"
        " const hasM22=Object.prototype.hasOwnProperty.call(q,'m22');"
        "if(r.context?.profile?.revision===SOV_D_PROFILE_REVISION){if(hasM22){const v=sovDValidateSavedStateD(q.m22);if(!v.ok)err(v.reason);}}else if(q.m22!=null)err('M22_UNEXPECTED');\n}",
        1, "SOV_D pure save validation")
    return replace_count(
        text,
        " for(const t of h.tubes){t.loaded=q.harpoon.tubes.find(q=>q.id===t.id).loaded;t.capOpen01=t.loaded?0:1;}r.mass.markWeaponsDirty('OWNER_INVENTORY_RESTORE_D');",
        " for(const t of h.tubes){t.loaded=q.harpoon.tubes.find(q=>q.id===t.id).loaded;t.capOpen01=t.loaded?0:1;}if(q.m22!=null){const v=sovDRestoreStateD(r,q.m22);if(!v.ok)throw Error('M22_RESTORE_'+v.reason);}r.mass.markWeaponsDirty('OWNER_INVENTORY_RESTORE_D');",
        1, "SOV_D save restore")


def patch_mass_inventory(text: str) -> str:
    old = ("function profileWeaponMassNodesA(runtime,make){if(sovHullA(runtime))return [];\n"
           "  const p=resolveShipProfile(runtime.profileId),w=p.mass.weapons,out=[]")
    new = ("function profileWeaponMassNodesA(runtime,make){const p=resolveShipProfile(runtime.profileId);"
           "if(sovHullA(runtime)){if(p?.revision!==SOV_D_PROFILE_REVISION)return [];"
           "const s=sovDStateD(runtime),rows=s?.launchers??p?.weapons?.m22?.launchers??[];"
           "return rows.map(l=>{const hp=SOV_D_LAUNCHERS.find(q=>q.id===l.id),"
           "rounds=s?(Number(l.magazineRounds)+(l.readyRound?1:0)):Number(l.rounds);"
           "if(!hp||!Number.isInteger(rounds)||rounds<0||rounds>SOV_D_LAUNCHER_SPEC.roundsPerLauncher)"
           "throw Error('SOV_D_M22_MASS_INVENTORY_INVALID:'+String(l.id));"
           "return make('m22.'+l.id+'.rounds','ORDNANCE_DYNAMIC',rounds*SOV_D_9M38_SPEC.launchMassKg,"
           "{x:hp.pivotM.x,y:hp.pivotM.y,z:hp.pivotM.z-2},"
           "'PROFILE_REGISTERED_M22_LAUNCHER_MAGAZINE');});}\n"
           "  const w=p.mass.weapons,out=[]")
    return replace_count(text, old, new, 1,
                         "SOV_D dynamic 9M38 inventory mass")


def patch_runtime_emitters(text: str) -> str:
    """Gate directed fire-control emitters on their exact live director."""
    helper_anchor = "function electronicShipPhysicalEmittersDeclaredA(r){"
    helper = (
        "function shipRuntimeEmitterDecisionD(r,entry){\n"
        "  const key=entry?.runtimeEmissionKey;\n"
        "  if(key==null)return {required:false,allowed:true,reason:null,state:null};\n"
        "  const states=r?.combatSystem?.fireControl?.runtimeEmitterStates;\n"
        "  if(!(states instanceof Map))return {required:true,allowed:false,reason:'RUNTIME_MAP_MISSING',state:null};\n"
        "  const state=states.get(String(key));\n"
        "  if(!state)return {required:true,allowed:false,reason:'RUNTIME_STATE_MISSING',state:null};\n"
        "  if(String(state.equipmentId)!==String(entry.id)||String(state.ownerEntityId)!==String(r.entityId))return {required:true,allowed:false,reason:'RUNTIME_STATE_OWNER_OR_EQUIPMENT_MISMATCH',state};\n"
        "  const age=simStepCounter-Number(state.step);\n"
        "  if(!Number.isFinite(age)||age<0||age>1)return {required:true,allowed:false,reason:'RUNTIME_STATE_STALE',state};\n"
        "  return {required:true,allowed:state.emissionActive===true,reason:state.emissionActive===true?null:'RUNTIME_NOT_EMITTING',state};\n"
        "}\n"
        + helper_anchor
    )
    text = replace_count(text, helper_anchor, helper, 1,
                         "SOV_D exact runtime-emitter decision helper")
    text = replace_count(
        text,
        "  for(const q of registry.entries){\n    if(q.outputKind!=='RADAR'||!emconEquipmentDecisionB(r,q.id).allowed)continue;",
        "  for(const q of registry.entries){\n    if(q.outputKind!=='RADAR'||!emconEquipmentDecisionB(r,q.id).allowed)continue;\n    if(!shipRuntimeEmitterDecisionD(r,q).allowed)continue;",
        1, "SOV_D exact physical-emitter runtime gate")
    text = replace_count(
        text,
        "r.navigation.heading+(own?(q.rotorKey==='SPQ'?spq9bRotorAngle:bridgeMasterERotorAngle):o.rotors[q.rotorKey])",
        "r.navigation.heading+(own?(q.rotorKey==='SPQ'?spq9bRotorAngle:q.rotorKey==='NAV'?bridgeMasterERotorAngle:o.rotors[q.rotorKey]):o.rotors[q.rotorKey])",
        1, "SOV_D neutral declared-emitter rotor selection")
    old_shadow = (
        "    const decision=emconEquipmentDecisionB(r,entry.id),existing=rows.some(row=>row.family===entry.family&&row.emitterClass===entry.emitterClass);\n"
        "    EMCON_B_AUDIT.comparisons++;profile.comparisons++;\n"
        "    if(decision.emissionActive===existing)continue;\n"
        "    EMCON_B_AUDIT.mismatches++;profile.mismatches++;\n"
        "    if(EMCON_B_AUDIT.examples.length<32)EMCON_B_AUDIT.examples.push({profileId:r.profileId,entityId:r.entityId,equipmentId:entry.id,existing,decision});"
    )
    new_shadow = (
        "    const decision=emconEquipmentDecisionB(r,entry.id),runtime=shipRuntimeEmitterDecisionD(r,entry),expected=decision.emissionActive&&runtime.allowed,existing=rows.some(row=>row.family===entry.family&&row.emitterClass===entry.emitterClass);\n"
        "    EMCON_B_AUDIT.comparisons++;profile.comparisons++;\n"
        "    if(expected===existing)continue;\n"
        "    EMCON_B_AUDIT.mismatches++;profile.mismatches++;\n"
        "    if(EMCON_B_AUDIT.examples.length<32)EMCON_B_AUDIT.examples.push({profileId:r.profileId,entityId:r.entityId,equipmentId:entry.id,existing,decision,runtimeReason:runtime.reason,expected});"
    )
    text = replace_count(text, old_shadow, new_shadow, 1,
                         "SOV_D runtime-aware EMCON shadow audit")
    text = replace_count(
        text,
        "sensorKey:'mr123',hardpointKey:d.id==='MR123_PORT'?'mr123Port':'mr123Starboard',mountKind:'PROFILE_HARDPOINT',bandMode:'FIXED',band:SOV_C_MR123_SPEC.band,",
        "sensorKey:'mr123',runtimeEmissionKey:d.id,hardpointKey:d.id==='MR123_PORT'?'mr123Port':'mr123Starboard',mountKind:'PROFILE_HARDPOINT',bandMode:'FIXED',band:'IJ',documentaryBand:SOV_C_MR123_SPEC.band,",
        1, "SOV_C MR-123 runtime emitter registration")
    text = replace_count(
        text, " e.sovCiwsC=s;return s;",
        " e.sovCiwsC=s;for(const d of s.directors)sovDPublishEmitterStateD(r,d);return s;",
        1, "SOV_C initial MR-123 runtime emitter state")
    text = replace_count(
        text,
        "d.operational=sovCDirectorOperationalC(r,d);d.emissionActive=d.operational.emissionActive;const candidates=",
        "d.operational=sovCDirectorOperationalC(r,d);const candidates=",
        1, "SOV_C cue-owned MR-123 emission")
    text = replace_count(
        text,
        "d.cue=cue;sovCDirectorAimC(r,d,cue,dt);",
        "d.cue=cue;d.emissionActive=!!d.operational.emissionActive&&!!cue;sovDPublishEmitterStateD(r,d);sovCDirectorAimC(r,d,cue,dt);",
        1, "SOV_C MR-123 runtime emitter publication")
    return replace_count(
        text,
        "['SEARCH_RADAR','ACTIVE_SEEKER','JAMMER']",
        "['SEARCH_RADAR','FIRE_CONTROL_RADAR','ACTIVE_SEEKER','JAMMER']",
        2, "SOV_D FIRE_CONTROL_RADAR ESM classification")


def patch_weapon_link(text: str) -> str:
    text = replace_count(
        text,
        "function weaponLinkB3Init(m,profile=null){\n    if(m._weaponLinkB3)return m._weaponLinkB3;",
        "function weaponLinkB3Init(m,profile=null){\n    if(m._weaponLinkB3)return m._weaponLinkB3;",
        2, "SOV_D weapon-link live-copy guard")
    old = ("m._weaponLinkB3=WEAPON_LINK_B3.create(p,{id:m.id,seed:SIM_SEED_BASE,\n"
           "      launcherId:ACTIVE_SHIP_RUNTIME.entityId??'ACTIVE',trackId:m.assignedTargetId??null,")
    new = ("const provider=sovDWeaponLinkProviderD(m),providerLauncher="
           "sovDWeaponLinkProviderValueD(provider,'launcherId',m);\n"
           "    m._weaponLinkB3=WEAPON_LINK_B3.create(p,{id:m.id,seed:SIM_SEED_BASE,\n"
           "      launcherId:providerLauncher==null?(ACTIVE_SHIP_RUNTIME.entityId??'ACTIVE'):providerLauncher,trackId:m.assignedTargetId??null,")
    text = replace_count(text, old, new, 2, "SOV_D weapon-link launcher provider")
    text = replace_count(
        text, "const r=weaponLinkB3Init(m),now=weaponLinkB3Now(m);\n    if(m.dead)",
        "const r=weaponLinkB3Init(m),now=weaponLinkB3Now(m),provider=sovDWeaponLinkProviderD(m);\n    if(m.dead)",
        2, "SOV_D weapon-link tick provider")
    text = replace_count(
        text, "uplinkAvailable:m.dlAlive===true,",
        "uplinkAvailable:provider?!!sovDWeaponLinkProviderValueD(provider,'uplinkAvailable',m,now,r):m.dlAlive===true,",
        2, "SOV_D weapon-link uplink provider")
    text = replace_count(
        text, "downlinkAvailable:!shipEquipmentOfflineV1()&&!emconActive,",
        "downlinkAvailable:provider?!!sovDWeaponLinkProviderValueD(provider,'downlinkAvailable',m,now,r):(!shipEquipmentOfflineV1()&&!emconActive),",
        2, "SOV_D weapon-link downlink provider")
    return replace_count(
        text,
        "const raw=explicitTrack===undefined?(r.trackId!=null?tracks.get(r.trackId):null):explicitTrack;",
        "const raw=explicitTrack===undefined?(provider?sovDWeaponLinkProviderValueD(provider,'track',r.trackId,m,now):(r.trackId!=null?tracks.get(r.trackId):null)):explicitTrack;",
        2, "SOV_D observed-track weapon-link provider")


def patch_sarh_provider(text: str) -> str:
    text = replace_count(
        text,
        "function _sarhAssignedIlluminator(m){ return m?SPG62_ILLUMINATORS.find(i=>i.id===m._illuminatorId)||null:null; }",
        "function _sarhAssignedIlluminator(m){const provider=sovDSarhProviderD(m);return provider?provider.assignedIlluminator(m):(m?SPG62_ILLUMINATORS.find(i=>i.id===m._illuminatorId)||null:null);}",
        2, "SOV_D SARH assigned-illuminator provider")
    old = ("function _sarhIlluminatorWorldState(ill){\n    if(!ill)return null;\n"
           "    const ax=aircraft.x(),ay=aircraft.y(),along=metersToWorld(ill.oX??0),cross=metersToWorld(ill.oY??0);\n"
           "    const ch=Math.cos(shipNav.heading),sh=Math.sin(shipNav.heading);\n"
           "    return {x:ax+ch*along-sh*cross,y:ay+sh*along+ch*cross,z:ill.height??SPG62_FWD_HEIGHT_M,\n"
           "      vx:worldSpeedToMps(shipNav.vx??0),vy:worldSpeedToMps(shipNav.vy??0),vz:0};\n  }")
    new = ("function _sarhIlluminatorWorldState(m,ill){\n    if(!ill)return null;const provider=sovDSarhProviderD(m);\n"
           "    if(provider){const q=provider.illuminatorWorldState(m,ill);if(!q)return null;return {x:metersToWorld(q.xM),y:metersToWorld(q.yM),z:q.zM,vx:q.vxMps,vy:q.vyMps,vz:q.vzMps??0,boresight:q.boresight};}\n"
           "    const ax=aircraft.x(),ay=aircraft.y(),along=metersToWorld(ill.oX??0),cross=metersToWorld(ill.oY??0);\n"
           "    const ch=Math.cos(shipNav.heading),sh=Math.sin(shipNav.heading);\n"
           "    return {x:ax+ch*along-sh*cross,y:ay+sh*along+ch*cross,z:ill.height??SPG62_FWD_HEIGHT_M,\n"
           "      vx:worldSpeedToMps(shipNav.vx??0),vy:worldSpeedToMps(shipNav.vy??0),vz:0};\n  }")
    text = replace_count(text, old, new, 2,
                         "SOV_D SARH illuminator world-state provider")
    old = ("const p=SAM_SARH_RF_PROFILE,ill=_sarhAssignedIlluminator(m);if(!m||!cueTrack||!ill||m.sarhAlive!==true||emconActive||!spg62ServoMount(ill.id)?.emitting||SPG62_ENGAGEMENT_STATE.get(m.assignedTargetId)?.illId!==ill.id)return [];\n"
           "    const txW=_sarhIlluminatorWorldState(ill)")
    new = ("const p=sovDSarhProfileD(m,SAM_SARH_RF_PROFILE),provider=sovDSarhProviderD(m),ill=_sarhAssignedIlluminator(m);if(!m||!cueTrack||!ill||(provider?!provider.illuminationAvailable(m,cueTrack,ill):(m.sarhAlive!==true||emconActive||!spg62ServoMount(ill.id)?.emitting||SPG62_ENGAGEMENT_STATE.get(m.assignedTargetId)?.illId!==ill.id)))return [];\n"
           "    const txW=_sarhIlluminatorWorldState(m,ill)")
    text = replace_count(text, old, new, 2,
                         "SOV_D physical SARH transmitter gate")
    text = replace_count(
        text,
        "const tgtBrgRel=angNorm(Math.atan2(ref.y-aircraft.y(),ref.x-aircraft.x())-shipNav.heading),mountGain=spg62Quality(ill,tgtBrgRel);",
        "const tgtBrgRel=provider?0:angNorm(Math.atan2(ref.y-aircraft.y(),ref.x-aircraft.x())-shipNav.heading),mountGain=provider?provider.mountGain(m,ill,ref):spg62Quality(ill,tgtBrgRel);",
        2, "SOV_D SARH mount-mask provider")
    text = replace_count(
        text,
        "const txBeam=_sarhIlluminatorBeamGain(txGeom,spg62ServoBoresight(ill.id));",
        "const providerVector=provider?provider.boresight(m,ill):null,providerBore=providerVector?{az:Math.atan2(providerVector.y,providerVector.x),el:Math.atan2(providerVector.z,Math.hypot(providerVector.x,providerVector.y))}:null,txBeam=_sarhIlluminatorBeamGain(txGeom,providerBore??spg62ServoBoresight(ill.id));",
        2, "SOV_D SARH boresight provider")
    text = replace_count(text, "_sarhTruthReflectorPool(m,SAM_SARH_RF_PROFILE.rfBandTag)",
                         "_sarhTruthReflectorPool(m,p.rfBandTag)", 2,
                         "SOV_D SARH reflector band")
    text = replace_count(text, "maritimeRfSeaClutterFieldWip13A3({band:SAM_SARH_RF_PROFILE.rfBandTag,",
                         "maritimeRfSeaClutterFieldWip13A3({band:p.rfBandTag,", 2,
                         "SOV_D SARH clutter band")
    text = replace_count(text, "maritimeRfWeatherPathFactorWip13A3(SAM_SARH_RF_PROFILE.rfBandTag,txRangeKm+rxRangeKm)",
                         "maritimeRfWeatherPathFactorWip13A3(p.rfBandTag,txRangeKm+rxRangeKm)", 2,
                         "SOV_D SARH weather band")
    text = replace_count(
        text,
        "function _sarhReflectorBistaticRcsM2(ref,txWorld,m){\n    return rfReflectorBistaticRcsM2Wip13A2(ref,SAM_SARH_RF_PROFILE.rfBandTag,txWorld,{x:m.x,y:m.y,z:m.z??0});",
        "function _sarhReflectorBistaticRcsM2(ref,txWorld,m){\n    const p=sovDSarhProfileD(m,SAM_SARH_RF_PROFILE);return rfReflectorBistaticRcsM2Wip13A2(ref,p.rfBandTag,txWorld,{x:m.x,y:m.y,z:m.z??0});",
        1, "SOV_D SARH bistatic RCS band")
    text = replace_count(
        text,
        "function _sarhReceiverBeamGain(m,rxGeom,angularExtentRad){\n    const p=SAM_SARH_RF_PROFILE,",
        "function _sarhReceiverBeamGain(m,rxGeom,angularExtentRad){\n    const p=sovDSarhProfileD(m,SAM_SARH_RF_PROFILE),",
        1, "SOV_D SARH receiver profile")
    text = replace_count(
        text,
        "function _sarhMonopulseMeasurementLegacyU4A(m,cluster){\n    if(!cluster?.length)return null;const p=SAM_SARH_RF_PROFILE,",
        "function _sarhMonopulseMeasurementLegacyU4A(m,cluster){\n    if(!cluster?.length)return null;const p=sovDSarhProfileD(m,SAM_SARH_RF_PROFILE),",
        2, "SOV_D SARH monopulse profile")
    old = ("const p=SAM_SARH_RF_PROFILE,s=_sarhEnsureTrackState(m);s.timeS+=dt;_sarhEkfPredict(s,dt);_sarhServoCue(m,s,cueTrack,dt);\n"
           "    const hasIll=!!cueTrack&&(m._illuminatorId!=null)&&m.sarhAlive===true&&!emconActive;")
    new = ("const p=sovDSarhProfileD(m,SAM_SARH_RF_PROFILE),provider=sovDSarhProviderD(m),s=_sarhEnsureTrackState(m);s.timeS+=dt;_sarhEkfPredict(s,dt);_sarhServoCue(m,s,cueTrack,dt);\n"
           "    const assigned=_sarhAssignedIlluminator(m),hasIll=provider?!!(cueTrack&&assigned&&provider.illuminationAvailable(m,cueTrack,assigned)):(!!cueTrack&&(m._illuminatorId!=null)&&m.sarhAlive===true&&!emconActive);")
    text = replace_count(text, old, new, 2,
                         "SOV_D SARH per-tick availability provider")
    text = replace_count(
        text,
        "function getSarhTargetStateV1(m, cueTrack, dt){\n    const s=",
        "function getSarhTargetStateV1(m, cueTrack, dt){\n    const p=sovDSarhProfileD(m,SAM_SARH_RF_PROFILE),s=",
        2, "SOV_D SARH guidance-consumer profile")
    for old_value, new_value, label in (
        ("(SAM_SARH_RF_PROFILE.authorityFreshHitS??.14)", "(p.authorityFreshHitS??.14)", "fresh authority"),
        ("(SAM_SARH_RF_PROFILE.authorityStableTrackS??.22)", "(p.authorityStableTrackS??.22)", "stable authority"),
        ("(SAM_SARH_RF_PROFILE.authorityMinSnr??.45)", "(p.authorityMinSnr??.45)", "SNR authority"),
        ("(SAM_SARH_RF_PROFILE.authorityHoldMaxMissS??.95)", "(p.authorityHoldMaxMissS??.95)", "hold authority"),
        ("state==='TRACK'?SAM_SARH_RF_PROFILE.trackHz:SAM_SARH_RF_PROFILE.reacquireHz", "state==='TRACK'?p.trackHz:p.reacquireHz", "latency profile"),
    ):
        text = replace_count(text, old_value, new_value, 2,
                             f"SOV_D SARH {label}")
    return text


def patch_sarh_profile_threading(text: str) -> str:
    """Pass the immutable per-missile SARH profile through the RF call tree.

    Omitting the final argument preserves the accepted SM-2 profile. M-22
    roots pass their dedicated profile; no mutable global selector is used.
    """
    text = replace_count(
        text,
        "function seekerU4SarhBistaticPowerA(rcsM2,txRangeKm,rxRangeKm,txGain=1,rxGain=1,txLosQ=1,rxLosQ=1,envQ=1){\n  const p=SAM_SARH_RF_PROFILE;",
        "function seekerU4SarhBistaticPowerA(rcsM2,txRangeKm,rxRangeKm,txGain=1,rxGain=1,txLosQ=1,rxLosQ=1,envQ=1,p=SAM_SARH_RF_PROFILE){",
        1, "SOV_D U4 SARH power profile")
    text = replace_count(
        text,
        "function seekerU4SarhUnresolvedA(a,b){\n  const p=SAM_SARH_RF_PROFILE,dr=",
        "function seekerU4SarhUnresolvedA(a,b,p=SAM_SARH_RF_PROFILE){\n  const dr=",
        1, "SOV_D U4 SARH resolution profile")
    text = replace_count(
        text,
        "function _sarhNormalizedBistaticPowerLegacyU4A(rcsM2,txRangeKm,rxRangeKm,txGain=1,rxGain=1,txLosQ=1,rxLosQ=1,envQ=1){\n    const p=SAM_SARH_RF_PROFILE;",
        "function _sarhNormalizedBistaticPowerLegacyU4A(rcsM2,txRangeKm,rxRangeKm,txGain=1,rxGain=1,txLosQ=1,rxLosQ=1,envQ=1,p=SAM_SARH_RF_PROFILE){",
        1, "SOV_D legacy SARH power profile")
    text = replace_count(
        text,
        "function _sarhNormalizedBistaticPower(rcsM2,txRangeKm,rxRangeKm,txGain=1,rxGain=1,txLosQ=1,rxLosQ=1,envQ=1){\n    const legacy=_sarhNormalizedBistaticPowerLegacyU4A(rcsM2,txRangeKm,rxRangeKm,txGain,rxGain,txLosQ,rxLosQ,envQ),common=seekerU4SarhBistaticPowerA(rcsM2,txRangeKm,rxRangeKm,txGain,rxGain,txLosQ,rxLosQ,envQ);",
        "function _sarhNormalizedBistaticPower(rcsM2,txRangeKm,rxRangeKm,txGain=1,rxGain=1,txLosQ=1,rxLosQ=1,envQ=1,p=SAM_SARH_RF_PROFILE){\n    const legacy=_sarhNormalizedBistaticPowerLegacyU4A(rcsM2,txRangeKm,rxRangeKm,txGain,rxGain,txLosQ,rxLosQ,envQ,p),common=seekerU4SarhBistaticPowerA(rcsM2,txRangeKm,rxRangeKm,txGain,rxGain,txLosQ,rxLosQ,envQ,p);",
        1, "SOV_D routed SARH power profile")

    # One owner copy was already adapted by patch_sarh_provider; normalize both.
    text = replace_count(
        text,
        "function _sarhReflectorBistaticRcsM2(ref,txWorld,m){\n    const p=sovDSarhProfileD(m,SAM_SARH_RF_PROFILE);return rfReflectorBistaticRcsM2Wip13A2(ref,p.rfBandTag,",
        "function _sarhReflectorBistaticRcsM2(ref,txWorld,m,p=sovDSarhProfileD(m,SAM_SARH_RF_PROFILE)){\n    return rfReflectorBistaticRcsM2Wip13A2(ref,p.rfBandTag,",
        1, "SOV_D adapted SARH reflector profile")
    text = replace_count(
        text, "function _sarhTruthReflectorPool(m,band=SAM_SARH_RF_PROFILE.rfBandTag){",
        "function _sarhTruthReflectorPool(m,band=(sovDSarhProfileD(m,SAM_SARH_RF_PROFILE)?.rfBandTag??SAM_SARH_RF_PROFILE.rfBandTag)){",
        1, "SOV_D SARH reflector-pool band")
    text = replace_count(
        text,
        "function _sarhReceiverBeamGain(m,rxGeom,angularExtentRad){\n    const p=sovDSarhProfileD(m,SAM_SARH_RF_PROFILE),state=",
        "function _sarhReceiverBeamGain(m,rxGeom,angularExtentRad,p=sovDSarhProfileD(m,SAM_SARH_RF_PROFILE)){\n    const state=",
        1, "SOV_D adapted SARH receiver beam profile")
    text = replace_count(
        text,
        "function _sarhIlluminatorBeamGain(txGeom,cueGeom){const p=SAM_SARH_RF_PROFILE,off=",
        "function _sarhIlluminatorBeamGain(txGeom,cueGeom,p=SAM_SARH_RF_PROFILE){const off=",
        1, "SOV_D SARH illuminator beam profile")

    text = replace_count(
        text, "_sarhIlluminatorBeamGain(txGeom,providerBore??spg62ServoBoresight(ill.id))",
        "_sarhIlluminatorBeamGain(txGeom,providerBore??spg62ServoBoresight(ill.id),p)",
        2, "SOV_D SARH transmitter beam profile use")
    text = replace_count(text, "_sarhReceiverBeamGain(m,rxGeom,angExtent)",
                         "_sarhReceiverBeamGain(m,rxGeom,angExtent,p)", 2,
                         "SOV_D SARH receiver beam profile use")
    text = replace_count(text, "_sarhReflectorBistaticRcsM2(ref,txW,m)",
                         "_sarhReflectorBistaticRcsM2(ref,txW,m,p)", 2,
                         "SOV_D SARH RCS profile use")
    text = replace_count(
        text,
        "_sarhNormalizedBistaticPower(rcsM2,txRangeKm,rxRangeKm,mountGain*txBeam,1,txLosQ,rxLosQ,envQ)",
        "_sarhNormalizedBistaticPower(rcsM2,txRangeKm,rxRangeKm,mountGain*txBeam,1,txLosQ,rxLosQ,envQ,p)",
        2, "SOV_D SARH power profile use")
    text = replace_count(
        text, "function buildNavalSarhEchoPoolLegacyU4A(m,cueTrack){",
        "function buildNavalSarhEchoPoolLegacyU4A(m,cueTrack,p=sovDSarhProfileD(m,SAM_SARH_RF_PROFILE)){", 2,
        "SOV_D SARH echo-pool profile")
    text = replace_count(
        text,
        "const p=sovDSarhProfileD(m,SAM_SARH_RF_PROFILE),provider=sovDSarhProviderD(m),ill=_sarhAssignedIlluminator(m);",
        "const provider=sovDSarhProviderD(m),ill=_sarhAssignedIlluminator(m);",
        2, "SOV_D SARH echo-pool profile local removal")
    text = replace_count(
        text,
        "function buildNavalSarhEchoPool(m,cueTrack){\n    const legacy=buildNavalSarhEchoPoolLegacyU4A(m,cueTrack),route=",
        "function buildNavalSarhEchoPool(m,cueTrack,p=sovDSarhProfileD(m,SAM_SARH_RF_PROFILE)){\n    const legacy=buildNavalSarhEchoPoolLegacyU4A(m,cueTrack,p),route=",
        2, "SOV_D routed SARH echo-pool profile")

    text = replace_count(
        text,
        "function _sarhEchoesUnresolvedLegacyU4A(a,b){\n    const p=SAM_SARH_RF_PROFILE,dr=",
        "function _sarhEchoesUnresolvedLegacyU4A(a,b,p=SAM_SARH_RF_PROFILE){\n    const dr=",
        1, "SOV_D SARH legacy cell profile")
    text = replace_count(
        text,
        "function _sarhEchoesUnresolved(a,b){\n    const legacy=_sarhEchoesUnresolvedLegacyU4A(a,b),common=seekerU4SarhUnresolvedA(a,b);",
        "function _sarhEchoesUnresolved(a,b,p=SAM_SARH_RF_PROFILE){\n    const legacy=_sarhEchoesUnresolvedLegacyU4A(a,b,p),common=seekerU4SarhUnresolvedA(a,b,p);",
        1, "SOV_D SARH routed cell profile")
    text = replace_count(text, "function _sarhClusterEchoesLegacyU4A(echoes){",
                         "function _sarhClusterEchoesLegacyU4A(echoes,p=SAM_SARH_RF_PROFILE){", 1,
                         "SOV_D SARH cluster profile")
    text = replace_count(text, "_sarhEchoesUnresolved(echoes[idx[q]],echoes[j])",
                         "_sarhEchoesUnresolved(echoes[idx[q]],echoes[j],p)", 1,
                         "SOV_D SARH cluster profile use")
    text = replace_count(
        text,
        "function _sarhClusterEchoes(echoes){\n    const legacy=_sarhClusterEchoesLegacyU4A(echoes),route=",
        "function _sarhClusterEchoes(echoes,p=SAM_SARH_RF_PROFILE){\n    const legacy=_sarhClusterEchoesLegacyU4A(echoes,p),route=",
        1, "SOV_D SARH routed cluster profile")
    text = replace_count(
        text,
        "function _sarhMonopulseMeasurementLegacyU4A(m,cluster){\n    if(!cluster?.length)return null;const p=sovDSarhProfileD(m,SAM_SARH_RF_PROFILE),",
        "function _sarhMonopulseMeasurementLegacyU4A(m,cluster,p=sovDSarhProfileD(m,SAM_SARH_RF_PROFILE)){\n    if(!cluster?.length)return null;const ",
        2, "SOV_D SARH monopulse profile")
    text = replace_count(
        text,
        "function _sarhMonopulseMeasurement(m,cluster){\n    const legacy=_sarhMonopulseMeasurementLegacyU4A(m,cluster),route=",
        "function _sarhMonopulseMeasurement(m,cluster,p=sovDSarhProfileD(m,SAM_SARH_RF_PROFILE)){\n    const legacy=_sarhMonopulseMeasurementLegacyU4A(m,cluster,p),route=",
        2, "SOV_D SARH routed monopulse profile")

    text = replace_count(text, "function _sarhBuildMeasurementSetLegacyU4A(m,cueTrack){",
                         "function _sarhBuildMeasurementSetLegacyU4A(m,cueTrack,p=sovDSarhProfileD(m,SAM_SARH_RF_PROFILE)){", 2,
                         "SOV_D SARH packet profile")
    text = replace_count(text, "txW=_sarhIlluminatorWorldState(ill)",
                         "txW=_sarhIlluminatorWorldState(m,ill)", 2,
                         "SOV_D SARH packet provider world state")
    text = replace_count(
        text,
        "echoes=buildNavalSarhEchoPool(m,cueTrack),clusters=_sarhClusterEchoes(echoes),measurements=[];",
        "echoes=buildNavalSarhEchoPool(m,cueTrack,p),clusters=_sarhClusterEchoes(echoes,p),measurements=[];",
        2, "SOV_D SARH packet cluster profile use")
    text = replace_count(text, "const mm=_sarhMonopulseMeasurement(m,c);",
                         "const mm=_sarhMonopulseMeasurement(m,c,p);", 2,
                         "SOV_D SARH packet monopulse profile use")
    text = replace_count(
        text,
        "function _sarhBuildMeasurementSet(m,cueTrack){\n    const legacy=_sarhBuildMeasurementSetLegacyU4A(m,cueTrack),route=",
        "function _sarhBuildMeasurementSet(m,cueTrack,p=sovDSarhProfileD(m,SAM_SARH_RF_PROFILE)){\n    const legacy=_sarhBuildMeasurementSetLegacyU4A(m,cueTrack,p),route=",
        2, "SOV_D SARH routed packet profile")

    text = replace_count(
        text,
        "function _sarhClampCov(s){if(!s?._kfP)return;const p=SAM_SARH_RF_PROFILE,P=",
        "function _sarhClampCov(s,p=SAM_SARH_RF_PROFILE){if(!s?._kfP)return;const P=",
        1, "SOV_D SARH covariance profile")
    text = replace_count(text, "function _sarhEkfPredict(s,dt){",
                         "function _sarhEkfPredict(s,dt,p=SAM_SARH_RF_PROFILE){", 1,
                         "SOV_D SARH prediction profile")
    text = replace_count(text, "    const p=SAM_SARH_RF_PROFILE;\n    const procA=",
                         "    const procA=", 1,
                         "SOV_D SARH prediction profile local removal")
    text = replace_count(text, "_symmetrizeClampP(N);_sarhClampCov(s);",
                         "_symmetrizeClampP(N);_sarhClampCov(s,p);", 1,
                         "SOV_D SARH prediction clamp profile use")
    text = replace_count(
        text,
        "function _sarhModeGates(s,stats){\n    const p=SAM_SARH_RF_PROFILE,mode=",
        "function _sarhModeGates(s,stats,p=SAM_SARH_RF_PROFILE){\n    const mode=",
        1, "SOV_D SARH gates profile")
    text = replace_count(text, "function _sarhAssociateMeasurements(m,s,measurements,tx,rx,cueTrack){",
                         "function _sarhAssociateMeasurements(m,s,measurements,tx,rx,cueTrack,p=SAM_SARH_RF_PROFILE){", 1,
                         "SOV_D SARH association profile")
    text = replace_count(text, "const g=_sarhModeGates(s,null);",
                         "const g=_sarhModeGates(s,null,p);", 1,
                         "SOV_D SARH initial gates profile use")
    text = replace_count(text, "const g=_sarhModeGates(s,st);",
                         "const g=_sarhModeGates(s,st,p);", 1,
                         "SOV_D SARH EKF gates profile use")
    text = replace_count(text, "const gate=_sarhModeGates(s,st);",
                         "const gate=_sarhModeGates(s,st,p);", 1,
                         "SOV_D SARH update gates profile use")
    text = replace_count(text, "function _sarhEkfUpdate(s,meas,m,tx,rx,cueTrack){",
                         "function _sarhEkfUpdate(s,meas,m,tx,rx,cueTrack,p=SAM_SARH_RF_PROFILE){", 1,
                         "SOV_D SARH update profile")
    text = replace_count(text, "_sarhClampCov(s);s.trackValid=true;return true;",
                         "_sarhClampCov(s,p);s.trackValid=true;return true;", 1,
                         "SOV_D SARH update clamp profile use")
    text = replace_count(text, "function _sarhServoCue(m,s,cueTrack,dt){",
                         "function _sarhServoCue(m,s,cueTrack,dt,p=sovDSarhProfileD(m,SAM_SARH_RF_PROFILE)){", 1,
                         "SOV_D SARH servo profile")
    text = replace_count(text, "deg(SAM_SARH_RF_PROFILE.gimbalSlewDegS)",
                         "deg(p.gimbalSlewDegS)", 1,
                         "SOV_D SARH servo rate profile use")
    text = replace_count(text, "function _sarhStoreDiagnostics(m,s,packet,selected){",
                         "function _sarhStoreDiagnostics(m,s,packet,selected,p=sovDSarhProfileD(m,SAM_SARH_RF_PROFILE)){", 1,
                         "SOV_D SARH diagnostics profile")
    text = replace_count(text, "m._v1SarhRfShadow={profileId:SAM_SARH_RF_PROFILE.id,",
                         "m._v1SarhRfShadow={profileId:p.id,", 1,
                         "SOV_D SARH diagnostics profile id")
    text = replace_count(
        text,
        "function _sarhUpdateStateMachineLegacyU4C(s,accepted,period,hasIll){\n    const p=SAM_SARH_RF_PROFILE;",
        "function _sarhUpdateStateMachineLegacyU4C(s,accepted,period,hasIll,p=SAM_SARH_RF_PROFILE){",
        1, "SOV_D SARH legacy state profile")
    text = replace_count(text, "function _sarhUpdateStateMachine(s,accepted,period,hasIll){",
                         "function _sarhUpdateStateMachine(s,accepted,period,hasIll,p=SAM_SARH_RF_PROFILE){", 1,
                         "SOV_D SARH routed state profile")
    text = replace_count(text, "seekerU4SarhStateC(s,accepted,period,hasIll,SAM_SARH_RF_PROFILE)",
                         "seekerU4SarhStateC(s,accepted,period,hasIll,p)", 1,
                         "SOV_D SARH active state profile use")
    text = replace_count(
        text,
        "seekerU4SarhStateC(shadow,accepted,period,hasIll,SAM_SARH_RF_PROFILE);const legacy=_sarhUpdateStateMachineLegacyU4C(s,accepted,period,hasIll);",
        "seekerU4SarhStateC(shadow,accepted,period,hasIll,p);const legacy=_sarhUpdateStateMachineLegacyU4C(s,accepted,period,hasIll,p);",
        1, "SOV_D SARH shadow state profile use")

    text = replace_count(text, "s.timeS+=dt;_sarhEkfPredict(s,dt);_sarhServoCue(m,s,cueTrack,dt);",
                         "s.timeS+=dt;_sarhEkfPredict(s,dt,p);_sarhServoCue(m,s,cueTrack,dt,p);", 2,
                         "SOV_D SARH root predictor profile use")
    text = replace_count(text, "packet=_sarhBuildMeasurementSet(m,cueTrack);",
                         "packet=_sarhBuildMeasurementSet(m,cueTrack,p);", 2,
                         "SOV_D SARH root packet profile use")
    text = replace_count(
        text,
        "_sarhAssociateMeasurements(m,s,packet.measurements,packet.tx,packet.rx,cueTrack);",
        "_sarhAssociateMeasurements(m,s,packet.measurements,packet.tx,packet.rx,cueTrack,p);",
        2, "SOV_D SARH root association profile use")
    text = replace_count(text, "_sarhEkfUpdate(s,selected,m,packet.tx,packet.rx,cueTrack);",
                         "_sarhEkfUpdate(s,selected,m,packet.tx,packet.rx,cueTrack,p);", 2,
                         "SOV_D SARH root EKF profile use")
    text = replace_count(
        text,
        "_sarhUpdateStateMachine(s,accepted,period,hasIll);_sarhStoreDiagnostics(m,s,packet,selected);",
        "_sarhUpdateStateMachine(s,accepted,period,hasIll,p);_sarhStoreDiagnostics(m,s,packet,selected,p);",
        2, "SOV_D SARH root state/diagnostic profile use")
    text = replace_count(
        text,
        "z:txW.z,vx:txW.vx,vy:txW.vy,vz:0}",
        "z:txW.z,vx:txW.vx,vy:txW.vy,vz:txW.vz??0}",
        4, "SOV_D SARH transmitter vertical velocity")
    return text


def patch_guidance(text: str) -> str:
    text = replace_count(
        text,
        "if(phase === 'TERMINAL' || phase === 'TRANSITION' || phase === 'ENDGAME'){\n      apn = computeAPNCorrectionV1(m, targetState, prof, dt);",
        "if(sovDGuidanceAllowsApnD(prof,phase)){\n      apn = computeAPNCorrectionV1(m, targetState, prof, dt);",
        2, "SOV_D PN-only APN exclusion")
    text = replace_count(
        text,
        "if(phase === 'TERMINAL' || phase === 'ENDGAME'){\n      zem = computeZEMCorrectionV1(m, targetState, prof);",
        "if(sovDGuidanceAllowsZemD(prof,phase)){\n      zem = computeZEMCorrectionV1(m, targetState, prof);",
        2, "SOV_D PN-only ZEM exclusion")
    old = ("const inTerm=ts.rangeKm<=termRange, inTrans=!inTerm&&ts.rangeKm<=termRange*1.6;\n"
           "          if(inTerm||inTrans){\n"
           "            const a=computeGuidanceAccelV1(m,ts,dt);")
    new = ("const terminalAuthority=sovDTerminalAuthorityD(prof,ts,termRange,prof.endgameRangeKm),"
           "inTerm=terminalAuthority.inTerminal,inTrans=terminalAuthority.inTransition;\n"
           "          if(inTerm||inTrans){\n"
           "            const a=computeGuidanceAccelV1(m,ts,dt,terminalAuthority.phaseOverride);")
    return replace_count(text, old, new, 2,
                         "SOV_D SARH-capture terminal authority")


def patch_m22_guidance_isolation(text: str) -> str:
    """Keep physical fuze truth and legacy Standard-Missile policy out of 9M38 guidance."""
    text = replace_live_count(text,
        "if(tr && m._predictedCPAm != null && m._rangeKmCached != null && m._predictedCPAm > 30){",
        "if(sovDLegacyTruthCpaSteeringAllowedD(m) && tr && m._predictedCPAm != null && m._rangeKmCached != null && m._predictedCPAm > 30){",
        2, "SOV_D truth-CPA steering isolation")
    text = replace_live_count(text,
        "      m._predictedCPAm = predictedCPAm;\n      m._predictedCPATime = predictedCPATime;\n      m._zemXm = zemXm;\n      m._zemYm = zemYm;\n      m._zemZm = zemZm;",
        "      if(sovDLegacyTruthCpaSteeringAllowedD(m)){\n        m._predictedCPAm=predictedCPAm;m._predictedCPATime=predictedCPATime;\n        m._zemXm=zemXm;m._zemYm=zemYm;m._zemZm=zemZm;\n      }else m._fuzeTruthCpaD={predictedCPAm,predictedCPATime,zemXm,zemYm,zemZm};",
        2, "SOV_D fuze-only truth CPA ledger")
    text = replace_live_count(text,
        "          const _zemX = m._zemXm != null ? Math.round(m._zemXm) : '?';\n          const _zemY = m._zemYm != null ? Math.round(m._zemYm) : '?';\n          const _zemZ = m._zemZm != null ? Math.round(m._zemZm) : '?';",
        "          const _zemX = Number.isFinite(zemXm) ? Math.round(zemXm) : '?';\n          const _zemY = Number.isFinite(zemYm) ? Math.round(zemYm) : '?';\n          const _zemZ = Number.isFinite(zemZm) ? Math.round(zemZm) : '?';",
        2, "SOV_D fuze-local CPA diagnostics")
    text = replace_live_count(text, "if(m.apnLastVxMps != null && dt > 1e-4){",
        "if(sovDLegacyAccelerationPredictionAllowedD(m) && m.apnLastVxMps != null && dt > 1e-4){", 4,
        "SOV_D PN-only acceleration estimator gate")
    text = replace_live_count(text, "      if(rangeKm > 5){\n        if(m.apnAx != null",
        "      if(sovDLegacyAccelerationPredictionAllowedD(m) && rangeKm > 5){\n        if(m.apnAx != null", 2,
        "SOV_D PN-only horizontal APN PIP gate")
    text = replace_live_count(text, "      if(m.apnAz != null && Math.abs(m.apnAz) > 1.0){",
        "      if(sovDLegacyAccelerationPredictionAllowedD(m) && m.apnAz != null && Math.abs(m.apnAz) > 1.0){", 2,
        "SOV_D PN-only vertical APN PIP gate")
    text = replace_live_count(text, "if((m.apnAx != null) && v_mps2 > 20 && r3M > 100){",
        "if(sovDLegacyAccelerationPredictionAllowedD(m) && (m.apnAx != null) && v_mps2 > 20 && r3M > 100){", 2,
        "SOV_D PN-only legacy turn-rate APN gate")
    text = replace_live_count(text, "var isFastHighInbound = (!isESSM && tgtSpdMpsEarly > 850",
        "var isFastHighInbound = (!isESSM && sovDStandardMissileHeuristicsAllowedD(m) && tgtSpdMpsEarly > 850", 2,
        "SOV_D exclude SM fast-high policy")
    text = replace_live_count(text, "} else if(!isESSM && rangeKm < 30 && trackQuality >= 0.70 &&",
        "} else if(!isESSM && sovDStandardMissileHeuristicsAllowedD(m) && rangeKm < 30 && trackQuality >= 0.70 &&", 2,
        "SOV_D exclude SM direct-impact policy")
    text = replace_live_count(text, "      if(!isESSM){\n        const predFac=isHighDiver?1.0:0.72;",
        "      if(!isESSM && sovDStandardMissileHeuristicsAllowedD(m)){\n        const predFac=isHighDiver?1.0:0.72;", 2,
        "SOV_D exclude SM vertical budget")
    text = replace_live_count(text, "if(isHighDiver && !isESSM && tgtZ>mslAlt+300){",
        "if(isHighDiver && !isESSM && sovDStandardMissileHeuristicsAllowedD(m) && tgtZ>mslAlt+300){", 2,
        "SOV_D exclude SM high-side bias")
    text = replace_live_count(text, "        if(!isESSM){\n          // WIP63: 'meet the diver from below'",
        "        if(!isESSM && sovDStandardMissileHeuristicsAllowedD(m)){\n          // WIP63: 'meet the diver from below'", 2,
        "SOV_D exclude SM below-margin policy")
    text = replace_live_count(text, "if(!isESSM && rangeKm>25 && (isFastHighInbound||isHighDiver)){",
        "if(!isESSM && sovDStandardMissileHeuristicsAllowedD(m) && rangeKm>25 && (isFastHighInbound||isHighDiver)){", 2,
        "SOV_D exclude SM high-target shelf")
    text = replace_live_count(text, "      m._sm2EnergyCorridor=null;\n      if(!isESSM){",
        "      m._sm2EnergyCorridor=null;\n      if(!isESSM && sovDStandardMissileHeuristicsAllowedD(m)){", 2,
        "SOV_D exclude SM energy corridor")
    text = replace_live_count(text, "if(!isESSM && !m._v1TerminalActive && rangeKm>24){",
        "if(!isESSM && sovDStandardMissileHeuristicsAllowedD(m) && !m._v1TerminalActive && rangeKm>24){", 2,
        "SOV_D exclude SM apex capture")
    text = replace_live_count(text, "if(!m.isESSM && !m._v1TerminalActive && (m._rangeKmCached ?? 0) > 25){",
        "if(!m.isESSM && sovDStandardMissileHeuristicsAllowedD(m) && !m._v1TerminalActive && (m._rangeKmCached ?? 0) > 25){", 2,
        "SOV_D exclude SM pitch/corridor capture")
    text = replace_live_count(text, "if(!m.isESSM&&!m._v1TerminalActive&&!m._wip79KappaActive&&(m._rangeKmCached??0)>20){",
        "if(!m.isESSM&&sovDStandardMissileHeuristicsAllowedD(m)&&!m._v1TerminalActive&&!m._wip79KappaActive&&(m._rangeKmCached??0)>20){", 2,
        "SOV_D exclude WIP77 Standard-Missile rate cap")
    text = replace_live_count(
        text,
        "m._v1SeaClearanceGuard=false;\n"
        "if(m.guidanceCore==='v1' && m.isESSM){\n"
        "  const sg=_samSeaClearanceRateGuard(m,true,m._rangeKmCached,dt);\n"
        "  if(sg){\n"
        "    m._v1SeaProjectedAltM=sg.projectedAltM;m._v1SeaMarginM=sg.marginM;\n"
        "    if(sg.active){omegaPitCmd=Math.max(omegaPitCmd,sg.omegaFloor);m._v1SeaClearanceGuard=true;m._v1SeaRequiredPitch=sg.requiredPitch;}\n"
        "  }\n"
        "}",
        "m._v1SeaClearanceGuard=false;\n"
        "if(m.guidanceCore==='v1' && m.isESSM){\n"
        "  const sg=_samSeaClearanceRateGuard(m,true,m._rangeKmCached,dt);\n"
        "  if(sg){\n"
        "    m._v1SeaProjectedAltM=sg.projectedAltM;m._v1SeaMarginM=sg.marginM;\n"
        "    if(sg.active){omegaPitCmd=Math.max(omegaPitCmd,sg.omegaFloor);m._v1SeaClearanceGuard=true;m._v1SeaRequiredPitch=sg.requiredPitch;}\n"
        "  }\n"
        "}else if(m.guidanceCore==='v1' && sovDIsM22MissileD(m)){\n"
        "  const sg=sovDM22SeaClearanceRateGuardD(m,m._rangeKmCached,dt);\n"
        "  if(sg){\n"
        "    m._v1SeaProjectedAltM=sg.projectedAltM;m._v1SeaMarginM=sg.marginM;\n"
        "    if(sg.active){omegaPitCmd=Math.max(omegaPitCmd,sg.omegaFloor);m._v1SeaClearanceGuard=true;m._v1SeaRequiredPitch=sg.requiredPitch;}\n"
        "  }\n"
        "}",
        2, "SOV_D profile-specific command-only sea-clearance guard")
    text = replace_count(text,
        "if(sixDofAuthorityReady&&((prof.id==='SM2MR_BLKIIIA_SIM'||prof.id==='SM2ER_BLKIV_SIM'||prof.id==='SM6_BLKIA_SIM')||(m.isESSM&&window.WIP136_ESSM_G_CAP_BYPASS))){",
        "if(sixDofAuthorityReady&&((prof.id==='SM2MR_BLKIIIA_SIM'||prof.id==='SM2ER_BLKIV_SIM'||prof.id==='SM6_BLKIA_SIM'||prof.id==='9M38_URAGAN_EARLY_SIM')||(m.isESSM&&window.WIP136_ESSM_G_CAP_BYPASS))){",
        3, "SOV_D dedicated 6DOF authority")
    return replace_count(text,
        "if(!['SM2MR_BLKIIIA_SIM','SM2ER_BLKIV_SIM','SM6_BLKIA_SIM','ESSM_BLK2_SIM'].includes(id))return false;",
        "if(!['SM2MR_BLKIIIA_SIM','SM2ER_BLKIV_SIM','SM6_BLKIA_SIM','ESSM_BLK2_SIM','9M38_URAGAN_EARLY_SIM'].includes(id))return false;",
        3, "SOV_D observation-only flight termination")


def patch_fuze_and_fragments(text: str) -> str:
    text = replace_count(
        text,
        "['SM2MR_BLKIIIA_SIM','SM2ER_BLKIV_SIM','SM6_BLKIA_SIM','ESSM_BLK2_SIM'].includes(m._v1Profile?.id)",
        "['SM2MR_BLKIIIA_SIM','SM2ER_BLKIV_SIM','SM6_BLKIA_SIM','ESSM_BLK2_SIM','9M38_URAGAN_EARLY_SIM'].includes(m._v1Profile?.id)",
        1, "SOV_D deterministic fuze applicability")
    text = replace_count(
        text, "function _wip143FuzeParamsForMissile(m){\n    if(m?.isESSM)",
        "function _wip143FuzeParamsForMissile(m){\n    if(sovDIsM22MissileD(m))return sovDM22FuzeProfileD();\n    if(m?.isESSM)",
        1, "SOV_D fuze profile binding")
    text = replace_count(
        text, "function _wip143FuzeDetectRadiusM(m){\n    if(m?.isESSM)",
        "function _wip143FuzeDetectRadiusM(m){\n    if(sovDIsM22MissileD(m))return sovDFuzeDetectRadiusD(m);\n    if(m?.isESSM)",
        1, "SOV_D fuze radius binding")
    text = replace_count(
        text, "const INTERCEPT_FRAGMENT_WARHEADS = Object.freeze({\n    SM2:Object.freeze({",
        "const INTERCEPT_FRAGMENT_WARHEADS = Object.freeze({\n    M22_9M38:sovDM22WarheadProfileD(),\n    SM2:Object.freeze({",
        1, "SOV_D fragment warhead registry")
    text = replace_count(
        text, "if(weaponType==='SM2'||weaponType==='ESSM'||weaponType==='RAM'){",
        "if(weaponType==='SM2'||weaponType==='ESSM'||weaponType==='RAM'||weaponType==='M22_9M38'){",
        2, "SOV_D fragment Pk routing")
    text = replace_count(
        text,
        "const key=m.isRAM?'RAM':m.isESSM?'ESSM':m.isSM6?'SM6':m.isSM2ER?'SM2ER':'SM2'",
        "const key=m._interceptWarheadKeyD??(m.isRAM?'RAM':m.isESSM?'ESSM':m.isSM6?'SM6':m.isSM2ER?'SM2ER':'SM2')",
        2, "SOV_D entity-owned naval contact key")
    # Both live contact paths must prefer the entity-owned warhead key.
    text = replace_count(
        text, "const weaponType=m.isESSM?'ESSM':(m.isRAM?'RAM':'SM2');",
        "const weaponType=m._interceptWarheadKeyD??(m.isESSM?'ESSM':(m.isRAM?'RAM':'SM2'));",
        text.count("const weaponType=m.isESSM?'ESSM':(m.isRAM?'RAM':'SM2');"),
        "SOV_D entity-owned fragment key")
    text = replace_count(
        text,
        "const _wpnT = m.isESSM ? 'ESSM' : 'SM2';",
        "const _wpnT = m._interceptWarheadKeyD ?? (m.isESSM ? 'ESSM' : 'SM2');",
        3, "SOV_D entity-owned intercept fragmentation key")
    text = replace_count(
        text,
        "const _wpnL = m.isESSM ? 'ESSM' : 'SM-2';",
        "const _wpnL = m._interceptWarheadKeyD==='M22_9M38' ? 'M-22 9M38' : (m.isESSM ? 'ESSM' : 'SM-2');",
        3, "SOV_D intercept result label")
    text = replace_count(
        text,
        "navalFuzeTargetD(m,ACTIVE_SHIP_RUNTIME)",
        "navalFuzeTargetD(m,m._m22OwnerRuntimeD??ACTIVE_SHIP_RUNTIME)",
        3, "SOV_D owner-local naval fuze target")
    text = replace_live_count(
        text,
        "  function updateMissile(m,dt){\n"
        "    try{return updateMissileBodyB3(m,dt);}\n"
        "    finally{if(m?.dead)weaponLinkB3Close(m,'MISSILE_ENDED');}\n"
        "  }",
        "  function updateMissile(m,dt){\n"
        "    const _m22PreviousD=sovDIsM22MissileD(m)?{x:m.x,y:m.y,z:m.z}:null;\n"
        "    try{return updateMissileBodyB3(m,dt);}\n"
        "    finally{sovDAccumulateFlightDistanceD(m,_m22PreviousD);if(m?.dead)weaponLinkB3Close(m,'MISSILE_ENDED');}\n"
        "  }",
        2, "SOV_D 9M38 cumulative arming travel")
    text = replace_live_count(
        text,
        "      const armRange = m.proxArmRangeKm ?? (Number(_armFuzeProfile?.armingRangeKm) || (m.isESSM ? 1.6 : 2.2));\n"
        "      if(effDkm < armRange){",
        "      const armRange = m.proxArmRangeKm ?? (Number(_armFuzeProfile?.armingRangeKm) || (m.isESSM ? 1.6 : 2.2));\n"
        "      if(sovDProximityFuzeArmingReadyD(m,_armFuzeProfile,effDkm,armRange)){",
        2, "SOV_D profile-owned fuze safety arming")
    text = replace_live_count(
        text,
        "      const _fuzeWeaponType = m.isESSM ? 'ESSM' : 'SM2';\n"
        "      const _fuzeExpectedMissM = Number.isFinite(predictedCPAm)",
        "      const _fuzeWeaponType = m._interceptWarheadKeyD ?? (m.isESSM ? 'ESSM' : 'SM2');\n"
        "      const _fuzeExpectedMissM = Number.isFinite(predictedCPAm)",
        2, "SOV_D profile-owned fragment lead time")
    return text


def patch_terminal_ordnance(text: str) -> str:
    """Register a dedicated 9M38 terminal body without aliasing Standard Missile."""
    text = replace_count(
        text,
        "    SM2:wip12bLiveSpec('SM2',{displayName:'SM-2MR Block IIIA'",
        "    M22_9M38:wip12bLiveSpec('M22_9M38',{displayName:'M-22 9M38',integrationMode:'COMMON_FRAGMENT_TERMINAL_EVENT',sourceClass:'SOV_D_EARLY_9M38_SIM_TUNED_TERMINAL',provenance:'9M38 early public mass and warhead total + dedicated SOV_D SIM_TUNED fragmentation/contact profile',surfaceTerminalAvailable:true,\n"
        "      spec:{caliberM:sovDM22MissileProfileD().diameterM,lengthM:sovDM22MissileProfileD().lengthM,massKg:sovDM22MissileProfileD().massKg,penetratorMassKg:sovDM22WarheadProfileD().gurneyDrivenMassKg,noseShape:'MISSILE_OGIVE',hardness01:.68,shatterResistance01:.40,ductility01:.50,payloadType:'CONTROLLED_FRAGMENTATION',explosiveMassKg:sovDM22WarheadProfileD().explosiveMassKg,fragmentModelId:'M22_9M38_FOCUSED',fuzeType:'DUAL_PROXIMITY_DIRECT_ACTION',armMode:'IMPACT',qualificationProfileId:'DIRECT_ACTION'},\n"
        "      fuze:{architecture:'DUAL_INDEPENDENT_PATH',channels:Object.freeze(['PROXIMITY','CONTACT_DIRECT_ACTION','DUD']),proximityProfileId:sovDM22FuzeProfileD().id,contactSourceClass:sovDM22FuzeProfileD().directActionFuze.sourceClass}}),\n"
        "    SM2:wip12bLiveSpec('SM2',{displayName:'SM-2MR Block IIIA'",
        1, "SOV_D dedicated WIP12B terminal ordnance")
    text = replace_count(
        text,
        "function wip12bWeaponKey(value){const q=String(value??'').toUpperCase().replace(/[^A-Z0-9]/g,'');if(q.includes('KH32'))return 'KH32';",
        "function wip12bWeaponKey(value){const q=String(value??'').toUpperCase().replace(/[^A-Z0-9]/g,'');if(q.includes('M22')||q.includes('9M38'))return 'M22_9M38';if(q.includes('KH32'))return 'KH32';",
        1, "SOV_D 9M38 terminal key normalization")
    text = replace_count(
        text,
        "rng1=SIM_RNG_STATE>>>0,entries=Object.values(WIP12B_LIVE_ORDNANCE),checks={\n"
        "      fiveLiveOrdnance:entries.length===5&&['KH32','KH35U','SM2','ESSM','RAM'].every(k=>WIP12B_LIVE_ORDNANCE[k]),",
        "rng1=SIM_RNG_STATE>>>0,entries=['KH32','KH35U','SM2','ESSM','RAM'].map(k=>WIP12B_LIVE_ORDNANCE[k]),checks={\n"
        "      fiveLiveOrdnance:entries.length===5&&entries.every(Boolean),\n"
        "      m22DedicatedTerminal:!!WIP12B_LIVE_ORDNANCE.M22_9M38&&WIP12B_LIVE_ORDNANCE.M22_9M38.spec.body.massKg===685&&WIP12B_LIVE_ORDNANCE.M22_9M38.spec.payload.fragmentModelId==='M22_9M38_FOCUSED',",
        1, "SOV_D preserve baseline WIP12B diagnostics plus 9M38")
    text = replace_count(
        text,
        "dualFuzeInterceptors:['SM2','ESSM','RAM'].every(k=>WIP12B_LIVE_ORDNANCE[k].fuze.channels.includes('PROXIMITY')&&WIP12B_LIVE_ORDNANCE[k].fuze.channels.includes('CONTACT_DIRECT_ACTION'))",
        "dualFuzeInterceptors:['SM2','ESSM','RAM','M22_9M38'].every(k=>WIP12B_LIVE_ORDNANCE[k].fuze.channels.includes('PROXIMITY')&&WIP12B_LIVE_ORDNANCE[k].fuze.channels.includes('CONTACT_DIRECT_ACTION'))",
        1, "SOV_D dual-fuze terminal diagnostic")
    text = replace_count(
        text,
        "{sourceShipId:m.ownerEntityId??ACTIVE_SHIP_RUNTIME.entityId,launchCleared:!m.vlsPhase&&(m.life??0)>2}",
        "{sourceShipId:m.ownerEntityId??ACTIVE_SHIP_RUNTIME.entityId,launchCleared:!m.vlsPhase&&(sovDIsM22MissileD(m)?sovDFuzeSafetyReadyD(m):((m.life??0)>2))}",
        1, "SOV_D contact launch-clear safety")
    return replace_count(
        text,
        "armed:!m.vlsPhase&&(m.life??0)>2,ageS:m.life",
        "armed:!m.vlsPhase&&(sovDIsM22MissileD(m)?sovDFuzeSafetyReadyD(m):((m.life??0)>2)),ageS:m.life",
        1, "SOV_D contact direct-action safety")


def patch_render_classification(text: str) -> str:
    text = replace_count(
        text,
        "    buildMissileMesh(kind,lengthM,diameterM,profileId=null){\n      const variant=WIP14A2_VARIANTS[profileId];",
        "    buildMissileMesh(kind,lengthM,diameterM,profileId=null){\n      if(profileId==='9M38_URAGAN_EARLY_SIM')return sovDBuild9M38RenderMeshD(this,lengthM,diameterM,profileId);\n      const variant=WIP14A2_VARIANTS[profileId];",
        1, "SOV_D 9M38 presentation mesh")
    old = ("const weaponType=m.isESSM?'ESSM':(m.isSM6?'SM6':(m.isSM2ER?'SM2ER':'SM2')),"
           "physicsProfileId=String(m._v1Profile?.id??WIP14A14_VLS_VARIANT_META[weaponType]?.profileId??'');\n"
           "    return {id:m.id,kind:m.isESSM?'ESSM':'SM2',weaponType,displayName:")
    new = ("const legacyClass={kind:m.isESSM?'ESSM':'SM2',weaponType:m.isESSM?'ESSM':"
           "(m.isSM6?'SM6':(m.isSM2ER?'SM2ER':'SM2'))},classified=sovDMissileRenderClassD(m,legacyClass),"
           "weaponType=classified.weaponType,physicsProfileId=String(m._visualProfileId??m._v1Profile?.id??WIP14A14_VLS_VARIANT_META[weaponType]?.profileId??'');\n"
           "    return {id:m.id,kind:classified.kind,weaponType,displayName:")
    return replace_count(text, old, new, 1,
                         "SOV_D read-only missile presentation classification")


def patch(text: str, *, bundle: str | None = None) -> str:
    if bundle is None:
        bundle, _ = source_bundle()
    text = replace_count(text, RUNTIME_INSERTION_ANCHOR,
                         bundle + "\n\n" + RUNTIME_INSERTION_ANCHOR, 1,
                         "SOV_D runtime/common insertion")
    text = patch_profile_registries(text)
    text = patch_owner_adapters(text)
    text = patch_track_alias_bridge(text)
    text = patch_sov_dispatch(text)
    text = patch_weapon_link(text)
    text = patch_sarh_provider(text)
    text = patch_sarh_profile_threading(text)
    text = patch_guidance(text)
    text = patch_m22_guidance_isolation(text)
    text = patch_fuze_and_fragments(text)
    text = patch_terminal_ordnance(text)
    text = patch_render_classification(text)
    text = patch_damage_and_snapshot(text)
    text = patch_runtime_emitters(text)
    text = patch_save(text)
    text = patch_mass_inventory(text)
    unresolved = [MASK_TOKEN]
    found = [token for token in unresolved if token in text]
    if found:
        raise SystemExit(f"unresolved SOV_D build tokens: {found}")
    return text


def inject_assets(raw: bytes, assets: dict[str, str]) -> bytes:
    rows = list(PACKED_MAIN_OPEN_PATTERN.finditer(raw))
    if len(rows) != 1:
        raise SystemExit(
            f"packed main opening tag: expected 1, found {len(rows)}")
    blocks = []
    for element_id, _ in ASSET_SCRIPTS:
        blocks.append(
            f'<script type="application/octet-stream" id="{element_id}" '
            f'data-compression="gzip">{assets[element_id]}</script>'
        )
    encoded = ("\n".join(blocks) + "\n").encode("ascii")
    pos = rows[0].start()
    return raw[:pos] + encoded + raw[pos:]


def build_bytes(raw: bytes) -> tuple[bytes, bytes, dict[str, Any]]:
    baseline_sha = sha256(raw)
    if baseline_sha != BASELINE_SHA256:
        raise SystemExit(
            f"SOV_D baseline SHA mismatch: expected {BASELINE_SHA256}, found {baseline_sha}")
    js_raw, packed = extract(raw)
    javascript_sha = sha256(js_raw)
    if javascript_sha != BASELINE_JAVASCRIPT_SHA256:
        raise SystemExit(
            "SOV_D baseline packed-JS SHA mismatch: "
            f"expected {BASELINE_JAVASCRIPT_SHA256}, found {javascript_sha}")
    try:
        baseline_js = js_raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SystemExit(f"SOV_D baseline packed JS is not UTF-8: {exc}") from exc
    bundle, source_hashes = source_bundle()
    candidate_js = patch(baseline_js, bundle=bundle).encode("utf-8")
    packed_candidate = base64.b64encode(gzip.compress(candidate_js, compresslevel=9, mtime=0))
    output = raw[:packed.start(2)] + packed_candidate + raw[packed.end(2):]
    assets, asset_meta = load_assets()
    output = inject_assets(output, assets)
    metadata: dict[str, Any] = {
        "baselineHtmlSha256": baseline_sha,
        "baselineJavascriptSha256": javascript_sha,
        "candidateJavascriptSha256": sha256(candidate_js),
        "candidateHtmlSha256": sha256(output),
        "candidateHtmlBytes": len(output),
        "assetManifestSha256": asset_meta["manifestSha256"],
        "assetArtifacts": asset_meta["artifacts"],
        **source_hashes,
    }
    return output, candidate_js, metadata


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path, nargs="?", default=DEFAULT_BASELINE)
    parser.add_argument("output", type=Path, nargs="?", default=DEFAULT_OUTPUT)
    parser.add_argument("--js-output", type=Path)
    args = parser.parse_args()
    if args.baseline.resolve() == args.output.resolve():
        raise SystemExit("SOV_D output must not overwrite SOV_C baseline")
    if args.output.name != OUTPUT_NAME:
        raise SystemExit(f"SOV_D output filename must be {OUTPUT_NAME}")
    output, candidate_js, metadata = build_bytes(args.baseline.read_bytes())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(output)
    if args.js_output:
        args.js_output.parent.mkdir(parents=True, exist_ok=True)
        args.js_output.write_bytes(candidate_js)
    for key, value in metadata.items():
        encoded = json.dumps(value, ensure_ascii=False, sort_keys=True) if isinstance(value, (dict, list)) else value
        print(f"{key}={encoded}")


if __name__ == "__main__":
    main()
