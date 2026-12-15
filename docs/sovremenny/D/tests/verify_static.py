#!/usr/bin/env python3
"""Fail-closed SOV_D deterministic build and integration contract gate."""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
D_ROOT = HERE.parent
ROOT = D_ROOT.parents[2]
DEFAULT_BASE = ROOT / "Aegis_SIM_v48_WIP_SOV_C.html"
DEFAULT_CANDIDATE = ROOT / "Aegis_SIM_v48_WIP_SOV_D.html"
PACKED = re.compile(rb'(data-c55-index="13">)([^<]+)')


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def unpack(raw: bytes) -> bytes:
    rows = list(PACKED.finditer(raw))
    if len(rows) != 1:
        raise AssertionError(f"packed-main-count:{len(rows)}")
    return gzip.decompress(base64.b64decode(rows[0].group(2), validate=True))


def function_rows(source: str, name: str) -> list[str]:
    rows: list[str] = []
    for match in re.finditer(rf"function\s+{re.escape(name)}\s*\(", source):
        brace = source.find("{", match.end())
        depth, quote, escaped = 0, None, False
        for index in range(brace, len(source)):
            char = source[index]
            if quote:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == quote:
                    quote = None
                continue
            if char in "'\"`":
                quote = char
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    rows.append(source[match.start() : index + 1])
                    break
    return rows


def load_builder(path: Path):
    spec = importlib.util.spec_from_file_location("sov_d_builder_gate", path)
    if spec is None or spec.loader is None:
        raise AssertionError("builder-import-spec")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def emit(report: dict[str, Any], output: Path | None) -> None:
    encoded = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(encoded, encoding="utf-8")
    print(json.dumps({"status": report["status"], "pass": report.get("pass", False), "failed": report.get("failed", []), "reason": report.get("reason")}, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASE)
    parser.add_argument("--candidate", type=Path, default=DEFAULT_CANDIDATE)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    required = [args.baseline, args.candidate, D_ROOT / "build.py", D_ROOT / "sov_d_runtime.js"]
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        report = {"schema": "AEGIS_SOV_D_STATIC_GATE_1", "status": "NOT_RUN", "pass": False, "reason": "INPUT_MISSING", "missing": missing}
        emit(report, args.output)
        raise SystemExit(2)

    checks: dict[str, bool] = {}
    details: dict[str, Any] = {}
    try:
        base_raw, candidate_raw = args.baseline.read_bytes(), args.candidate.read_bytes()
        base_js_raw, candidate_js_raw = unpack(base_raw), unpack(candidate_raw)
        base_js, candidate_js = base_js_raw.decode("utf-8"), candidate_js_raw.decode("utf-8")
        builder = load_builder(D_ROOT / "build.py")
        rebuilt, rebuilt_js, metadata = builder.build_bytes(base_raw)

        checks["baselinePinned"] = digest(base_raw) == getattr(builder, "BASELINE_SHA256", "")
        checks["baselineJavascriptPinned"] = digest(base_js_raw) == getattr(builder, "BASELINE_JAVASCRIPT_SHA256", "")
        checks["candidateName"] = args.candidate.name == getattr(builder, "OUTPUT_NAME", "Aegis_SIM_v48_WIP_SOV_D.html")
        checks["deterministicExactRebuild"] = rebuilt == candidate_raw and rebuilt_js == candidate_js_raw
        checks["javascriptUtf8"] = candidate_js_raw == candidate_js.encode("utf-8")

        required_tokens = [
            "9M38_URAGAN_EARLY_SIM", "SOV_D_M22_9M38_1", "sovDProfilePatchD",
            "sovDPrepareWeaponsD", "sovDWeaponCommandD", "sovDRenderSnapshotD",
            "M22_9M38_INS_D", "PN_ONLY", "PSEUDO_INERTIAL_RADIO_CORRECTION",
            "M22_9M38", "SOV_D_M22_OCCLUSION_MASK_1",
        ]
        checks["requiredContractsPresent"] = all(candidate_js.count(token) >= 1 for token in required_tokens)
        details["requiredTokenCounts"] = {token: candidate_js.count(token) for token in required_tokens}
        checks["runtimeTokenConsumed"] = "__SOV_D_RUNTIME_MASK_JSON__" not in candidate_js

        forbidden_aliases = [
            "profileId:'9M38_URAGAN_EARLY_SIM',launchType:'MK41",
            "profileId:'9M38_URAGAN_EARLY_SIM',vlsPhase:true",
            "M22_9M38_INS_D:'SM2", "M22_9M38_INS_D:'ESSM",
        ]
        checks["noM22VlsOrSmProfileAlias"] = not any(token in candidate_js for token in forbidden_aliases)

        runtime = (D_ROOT / "sov_d_runtime.js").read_text(encoding="utf-8")
        runtime_forbidden = ["consumeVlsCell", "allocateSARH", "SPG62_ILLUMINATORS", "_vlsInCell", "vlsPhase:true"]
        checks["runtimeNoVlsOrSpgAlias"] = not any(token in runtime for token in runtime_forbidden)
        details["runtimeForbiddenFound"] = [token for token in runtime_forbidden if token in runtime]
        checks["runtimeNoSmGuidanceClone"] = (
            "guidanceLaw:'PN_ONLY'" in runtime
            and not re.search(r"SAM_LOFT_B4_PROFILES|KAPPA|computeAPNCorrectionV1|computeZEMCorrectionV1", runtime)
        )

        # Cross-cutting integration seams which are easy to regress while the
        # isolated launcher/director contract still passes.
        checks["acceptedTrackAliasBridge"] = candidate_js.count(
            "const trackAliasD=Object.freeze({schema:'AEGIS_ACCEPTED_TRACK_ALIAS_BRIDGE_D_1'"
        ) == 1
        checks["preInitAndLiveMassLedger"] = (
            candidate_js.count("rows=s?.launchers??p?.weapons?.m22?.launchers??[]") == 1
            and "if(!s)return []" not in candidate_js
            and "oldLightshipKg-m22MassKg" in candidate_js
        )
        checks["saveMigrationIsMissingOnly"] = (
            "const hasM22=Object.prototype.hasOwnProperty.call(q,'m22')" in candidate_js
            and "if(hasM22){const v=sovDValidateSavedStateD(q.m22);if(!v.ok)err(v.reason);}" in candidate_js
            and "else if(q.m22!=null)err('M22_UNEXPECTED')" in candidate_js
        )
        checks["entityOwnedWarheadAndFuze"] = (
            candidate_js.count("const key=m._interceptWarheadKeyD??") == 2
            and candidate_js.count("const _wpnT = m._interceptWarheadKeyD ??") == 3
            and candidate_js.count("navalFuzeTargetD(m,m._m22OwnerRuntimeD??ACTIVE_SHIP_RUNTIME)") == 3
            and "navalFuzeTargetD(m,ACTIVE_SHIP_RUNTIME)" not in candidate_js
        )
        checks["m22DedicatedTerminalAndSafety"] = (
            candidate_js.count("M22_9M38:wip12bLiveSpec('M22_9M38'") == 1
            and candidate_js.count("const _fuzeWeaponType = m._interceptWarheadKeyD ??") == 2
            and candidate_js.count("sovDProximityFuzeArmingReadyD(m,_armFuzeProfile,effDkm,armRange)") == 2
            and candidate_js.count("sovDAccumulateFlightDistanceD(m,_m22PreviousD)") == 2
        )
        checks["m22TruthAndLegacyGuidanceIsolated"] = (
            candidate_js.count("sovDLegacyTruthCpaSteeringAllowedD(m) && tr && m._predictedCPAm") == 2
            and candidate_js.count("else m._fuzeTruthCpaD={predictedCPAm,predictedCPATime,zemXm,zemYm,zemZm}") == 2
            and candidate_js.count("sovDLegacyAccelerationPredictionAllowedD(m) && (m.apnAx != null)") == 2
            and candidate_js.count("sovDStandardMissileHeuristicsAllowedD(m)&&!m._v1TerminalActive") == 2
        )
        sea_helpers = function_rows(candidate_js, "sovDM22SeaClearanceRateGuardD")
        checks["m22CommandOnlySeaClearance"] = (
            len(sea_helpers) == 1
            and candidate_js.count(
                "sovDM22SeaClearanceRateGuardD(m,m._rangeKmCached,dt)"
            ) == 2
            and "publicEngagementAltitudeM?.min" in sea_helpers[0]
            and "policy:'SIM_TUNED_COMMAND_ONLY'" in sea_helpers[0]
            and not any(token in sea_helpers[0] for token in (
                "m.x=", "m.y=", "m.z=", "m.vx=", "m.vy=", "m.vz=",
                "m.speed=", "m.position=", "m.velocity=",
            ))
        )
        checks["sarhTransmitterVerticalVelocity"] = (
            candidate_js.count("z:txW.z,vx:txW.vx,vy:txW.vy,vz:txW.vz??0}") == 4
            and "z:txW.z,vx:txW.vx,vy:txW.vy,vz:0}" not in candidate_js
        )
        checks["runtimeDirectedEmitterGate"] = (
            candidate_js.count("function shipRuntimeEmitterDecisionD(") == 1
            and candidate_js.count("runtimeEmissionKey:d.id") == 2
            and candidate_js.count("['SEARCH_RADAR','FIRE_CONTROL_RADAR','ACTIVE_SEEKER','JAMMER']") == 2
            and "RUNTIME_STATE_OWNER_OR_EQUIPMENT_MISMATCH" in candidate_js
            and "RUNTIME_STATE_STALE" in candidate_js
        )

        protected = [
            "trackEkfPredict", "trackEkfUpdateRadar", "shipboardRadarEchoFieldWip13B13",
            "radarHorizonKm", "networkFixedStepG", "attackEvaluateH3", "defenseStepE",
            "_samSeaClearanceRateGuard",
        ]
        protected_rows: dict[str, Any] = {}
        for name in protected:
            before, after = function_rows(base_js, name), function_rows(candidate_js, name)
            before_hash = [digest(row.encode()) for row in before]
            after_hash = [digest(row.encode()) for row in after]
            protected_rows[name] = {"baseline": before_hash, "candidate": after_hash}
        checks["protectedSensorAndAiCoreExact"] = all(
            row["baseline"] and row["baseline"] == row["candidate"] for row in protected_rows.values()
        )
        details["protectedFunctions"] = protected_rows

        assets = json.loads((D_ROOT / "assets" / "manifest.json").read_text(encoding="utf-8"))
        asset_hashes = assets.get("artifactHashes", {})
        actual_assets = {
            name: digest((D_ROOT / "assets" / name).read_bytes()) for name in asset_hashes
        }
        checks["assetHashesExact"] = asset_hashes == actual_assets
        details["assetHashes"] = actual_assets

        with tempfile.TemporaryDirectory(prefix="sov-d-static-") as directory:
            js_path = Path(directory) / "candidate.js"
            js_path.write_bytes(candidate_js_raw)
            syntax = subprocess.run(["node", "--check", str(js_path)], capture_output=True, text=True)
        checks["javascriptSyntax"] = syntax.returncode == 0
        details["javascriptSyntaxStderr"] = syntax.stderr
        details["metadata"] = metadata
    except Exception as error:  # fail closed with evidence, never a false PASS
        report = {"schema": "AEGIS_SOV_D_STATIC_GATE_1", "status": "FAIL", "pass": False, "reason": f"{type(error).__name__}:{error}", "checks": checks, "details": details}
        emit(report, args.output)
        raise SystemExit(1) from error

    failed = [name for name, value in checks.items() if not value]
    report = {
        "schema": "AEGIS_SOV_D_STATIC_GATE_1", "status": "PASS" if not failed else "FAIL",
        "pass": not failed, "failed": failed, "checks": checks, "details": details,
        "baseline": {"path": str(args.baseline), "bytes": len(base_raw), "sha256": digest(base_raw), "javascriptSha256": digest(base_js_raw)},
        "candidate": {"path": str(args.candidate), "bytes": len(candidate_raw), "sha256": digest(candidate_raw), "javascriptSha256": digest(candidate_js_raw)},
    }
    emit(report, args.output)
    raise SystemExit(0 if not failed else 1)


if __name__ == "__main__":
    main()
