#!/usr/bin/env python3
"""SOV_B deterministic build, source boundary and protected-core audit."""
from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import importlib.util
import json
import re
import subprocess
import tempfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASELINE_SHA256 = "1d2b25cd22813c0187d8578e1cd1489f821222674ecb01cddd344f98da88d13d"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def packed(raw: bytes) -> tuple[bytes, re.Match[bytes]]:
    match = re.search(rb'(data-c55-index="13">)([^<]+)', raw)
    if not match:
        raise AssertionError("packed main missing")
    return gzip.decompress(base64.b64decode(match.group(2))), match


def spans(source: str, name: str) -> list[str]:
    """Use the repository's established lightweight named-function scanner."""
    out: list[str] = []
    for match in re.finditer(rf"function\s+{re.escape(name)}\s*\(", source):
        brace = source.find("{", match.end()); depth = 0; quote = None; escaped = False
        for index in range(brace, len(source)):
            char = source[index]
            if quote:
                if escaped: escaped = False
                elif char == "\\": escaped = True
                elif char == quote: quote = None
                continue
            if char in "'\"`": quote = char
            elif char == "{": depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    out.append(source[match.start():index + 1]); break
    return out


def function_hashes(source: str, name: str) -> list[str]:
    return [sha(row.encode()) for row in spans(source, name)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args(); args.out.mkdir(parents=True, exist_ok=True)

    baseline_raw = args.baseline.read_bytes(); candidate_raw = args.candidate.read_bytes()
    baseline_js_raw, baseline_match = packed(baseline_raw)
    candidate_js_raw, candidate_match = packed(candidate_raw)
    baseline_js = baseline_js_raw.decode(); candidate_js = candidate_js_raw.decode()

    spec = importlib.util.spec_from_file_location("sov_b_builder", HERE / "build.py")
    builder = importlib.util.module_from_spec(spec); assert spec.loader; spec.loader.exec_module(builder)
    rebuilt_js = builder.patch(baseline_js).encode()
    rebuilt_blob = base64.b64encode(gzip.compress(rebuilt_js, compresslevel=9, mtime=0))
    rebuilt = baseline_raw[:baseline_match.start(2)] + rebuilt_blob + baseline_raw[baseline_match.end(2):]

    protected_names = [
        "trackEkfPredict", "trackEkfUpdateRadar", "shipboardRadarEchoFieldWip13B13",
        "radarHorizonKm", "emconEquipmentDecisionB", "networkFixedStepG",
        "attackEvaluateH3", "defenseStepE", "computeInterceptPk", "applyInterceptResult",
    ]
    protected = {name: {"baseline": function_hashes(baseline_js, name), "candidate": function_hashes(candidate_js, name)} for name in protected_names}
    sensor_functions = "\n".join(spans(candidate_js, "observerFregatStepB") + spans(candidate_js, "sovFregatAirframeEvidenceB"))
    forbidden = [token for token in ["truthRef", "objectId", "profileId", "entityId", "_truthObject", "targetPool"] if token in sensor_functions]
    old_top_plate = [row for row in candidate_js.splitlines() if ("MR-760" in row or "Top Plate" in row) and "laterReplacementExcluded" not in row and "later replacement" not in row]

    checks = {
        "baselinePinned": sha(baseline_raw) == BASELINE_SHA256,
        "deterministicExactRebuild": rebuilt == candidate_raw,
        "onlyPackedMainChanged": baseline_raw[:baseline_match.start(2)] == candidate_raw[:candidate_match.start(2)] and baseline_raw[baseline_match.end(2):] == candidate_raw[candidate_match.end(2):],
        "candidateJavascriptUtf8": candidate_js_raw.decode().encode() == candidate_js_raw,
        "protectedCoreExact": all(row["baseline"] and row["baseline"] == row["candidate"] for row in protected.values()),
        "measurementPathNoTruthTokens": not forbidden,
        "earlyMr710Identity": all(token in candidate_js for token in ["MR-710 Fregat-MA", "Top Steer", "EARLY_PROJECT_956_MR710"]),
        "laterMr760NotActive": not old_top_plate,
        "publicRangeAndCapacityRecorded": all(token in candidate_js for token in ["publishedFighterRangeKm:230", "publishedMissileRangeKm:50", "trackCapacity:40"]),
        "unknownRfValuesTaggedSimTuned": all(token in candidate_js for token in ["scanAndMeasurement:'SIM_TUNED_NOT_REAL_EQUIPMENT_SPEC'", "sensitivity:'SIM_TUNED_NOT_RESULT_FITTED'", "passiveEsmCovarianceProvenance:'SIM_TUNED_SIDELOBE_AND_MULTIPATH_UNCERTAINTY'"]),
        "onlySensorCapabilityEnabled": "capabilities={npcOnly:true,allowedRoles:['ENEMY','NEUTRAL','UNASSIGNED'],sensors:true,weapons:false,electronicWarfare:false,aviation:false,scenarioNav:true}" in candidate_js,
        "onlyMr710ConsumerBinding": "{consumerId:'AIR_SEARCH_VOLUME',equipmentId:'MR_710_FREGAT_MA'}" in candidate_js,
        "modelNodeRegistered": all(token in candidate_js for token in ["modelNode:'fregat_yaw'", "modelShape:'BACK_TO_BACK_CURVED_REFLECTORS'", "simPosM[0]"]),
        "fixedStepOwned": "function observerFregatStepB(r,dt)" in candidate_js and "const period=1/spec.sampleRateHz" in candidate_js,
        "independentFregatRngOnlyOnSov": "sovHullA(r)?['SPY','SPQ','NAV','FREGAT']:['SPY','SPQ','NAV']" in candidate_js,
        "passiveCovarianceOnlyWhenDeclared": "Number.isFinite(q.passiveEsmCovarianceScale)?{passiveEsmCovarianceScale:q.passiveEsmCovarianceScale}:{}" in candidate_js,
    }
    with tempfile.TemporaryDirectory(prefix="sov-b-static-") as temp:
        js_path = Path(temp) / "candidate.js"; js_path.write_bytes(candidate_js_raw)
        syntax = subprocess.run(["node", "--check", str(js_path)], capture_output=True, text=True)
        checks["javascriptSyntax"] = syntax.returncode == 0

    report = {
        "schema": "AEGIS_SOV_B_STATIC_GATE_1", "pass": all(checks.values()), "checks": checks,
        "baseline": {"name": args.baseline.name, "bytes": len(baseline_raw), "sha256": sha(baseline_raw), "javascriptSha256": sha(baseline_js_raw)},
        "candidate": {"name": args.candidate.name, "bytes": len(candidate_raw), "sha256": sha(candidate_raw), "javascriptSha256": sha(candidate_js_raw)},
        "protectedFunctions": protected, "measurementForbiddenTokens": forbidden,
        "unexpectedLaterRadarReferences": old_top_plate,
    }
    (args.out / "static.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"pass": report["pass"], "checks": len(checks), "failed": [key for key, value in checks.items() if not value]}, ensure_ascii=False))
    raise SystemExit(0 if report["pass"] else 1)


if __name__ == "__main__":
    main()
