#!/usr/bin/env python3
"""Deterministic component checks for TRACK_DOMAIN_MEM_A.

The numerical checks execute the exact functions unpacked from the candidate
HTML.  Browser checks then execute the product's existing anonymous-RF and
cross-domain fixtures.  No truth object or entity identifier is supplied to
the functions under test.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
DEFAULT_HTML = ROOT / "Aegis_SIM_v48_WIP_TRACK_DOMAIN_MEM_A.html"
PACKER = ROOT / "docs/contact/track/B/build.py"
sys.path.insert(0, str(ROOT / "docs/helicopter/H"))
from browser import launch, load_fleet  # noqa: E402


def load_packer():
    spec = importlib.util.spec_from_file_location("track_domain_packer", PACKER)
    if spec is None or spec.loader is None:
        raise RuntimeError("PACKER_IMPORT_FAILED")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def strict(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2,
                      allow_nan=False, sort_keys=True) + "\n"


def scope(util: Any, source: str, name: str) -> str:
    start, end = util.scope_span(
        source, {"function": name, "occurrence": 0})
    return source[start:end].rstrip()


def run_exact_function_checks(util: Any, source: str) -> dict[str, Any]:
    functions = "\n".join([
        scope(util, source, "shipboardRadarDomainEvidenceWip13B13"),
        scope(util, source, "accumulateTrackDomainEvidenceWip13B13"),
        scope(util, source, "trackHasAirObservationFC"),
        scope(util, source, "trackSurfaceBackedWip13B14"),
        scope(util, source, "shipboardRadarLowSlowSurfaceEchoWip13B14"),
        scope(util, source, "updateTrackClassification"),
    ])
    program = f"""
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const lerp=(a,b,t)=>a+(b-a)*t;
const smoothstep=x=>x*x*(3-2*x);
const deg=x=>x*Math.PI/180;
const worldSpeedToMps=x=>x;
const spyTrackClosureMps=()=>0;
let simStepCounter=600;
const SIM_FIXED_DT=1/60,TRACK_HARD_TTL=16;
const WIP13B14_CROSS_DOMAIN_ASSOCIATION_CONTRACT=Object.freeze({{
  surfaceLikeMaxHeightM:140,surfaceLikeMaxSignificantDopplerMps:45,
  domainSwitchConfirmations:3
}});
{functions}
const ship=(rangeM,rawHeightM)=>shipboardRadarDomainEvidenceWip13B13({{
  estimatedSurfaceHeightM:rawHeightM,rangeM,rangeSigmaM:20,
  elRad:Math.atan2(rawHeightM,rangeM),elSigmaDeg:.12,
  verticalExtentM:8,rangeExtentM:58,crossExtentM:15,
  surfaceRelativeDopplerMps:4,radialVelSigmaMps:1.5,
  dopplerSpreadMps:.8,snr:80
}},{{}});
const height50=ship(50000,105),height100=ship(100000,209);
const air1200=shipboardRadarDomainEvidenceWip13B13({{
  estimatedSurfaceHeightM:1200,rangeM:50000,rangeSigmaM:20,
  elRad:Math.atan2(1200,50000),elSigmaDeg:.12,
  verticalExtentM:3,rangeExtentM:6,crossExtentM:5,
  surfaceRelativeDopplerMps:72,radialVelSigmaMps:2,
  dopplerSpreadMps:1.2,snr:24
}},{{}});
const fastLow=shipboardRadarDomainEvidenceWip13B13({{
  estimatedSurfaceHeightM:9,rangeM:50000,rangeSigmaM:20,
  elRad:Math.atan2(9,50000),elSigmaDeg:.12,
  verticalExtentM:.35,rangeExtentM:2.4,crossExtentM:.5,
  surfaceRelativeDopplerMps:235,radialVelSigmaMps:3,
  dopplerSpreadMps:.7,snr:28
}},{{}});
const decisiveAir={{surface:.03,air:.92,missile:.71,background:.01,quality:1,
  candidateDomain:'AIR',features:{{heightM:1200,heightEvidenceM:950,
  heightSigmaM:125,verticalM:3,alongM:4,crossM:3,
  significantDopplerMps:80,verticalStructure:.2,motion:.9,compact:.98}}}};
const decisiveSurface={{surface:.94,air:.02,missile:.03,background:.01,quality:1,
  candidateDomain:'SURFACE',features:{{heightM:8,heightEvidenceM:4,
  heightSigmaM:2,verticalM:8,alongM:58,crossM:15,
  significantDopplerMps:1,verticalStructure:.6,motion:.02,compact:.5}}}};
const tr={{domain:'SURFACE',classification:'SURFACE',classificationConfidence:.9,
  confirmed:true,sensorHits:8,sensorSource:'SPY1DV_SEARCH_HORIZON',
  z:8,vx:0,vy:0,vz:0,_domainEvidenceSamplesWip13B13:4,
  _domainEvidenceSurfaceWip13B13:.03,_domainEvidenceAirWip13B13:.92,
  _domainEvidenceMissileWip13B13:.71,_domainEvidenceBackgroundWip13B13:.01}};
const transitions=[];
for(let i=0;i<3;i++){{
  const prior={{surfaceEstablished:trackSurfaceBackedWip13B14(tr),
    airEstablished:tr.domain==='AIR'&&(tr.classification==='AIR'||tr.classification==='ASM')}};
  updateTrackClassification(tr,{{domainEvidence:decisiveAir,priorDomainState:prior}});
  transitions.push({{hit:i+1,domain:tr.domain,classification:tr.classification,
    airStreak:tr._domainSwitchAirStreakWip13B14??0}});
}}
const reset={{domain:'SURFACE',classification:'SURFACE',classificationConfidence:.8,
  confirmed:true,sensorHits:8,z:8,vx:0,vy:0,vz:0,
  _domainSwitchAirStreakWip13B14:2,_domainEvidenceSamplesWip13B13:5,
  _domainEvidenceSurfaceWip13B13:.94,_domainEvidenceAirWip13B13:.02,
  _domainEvidenceMissileWip13B13:.03,_domainEvidenceBackgroundWip13B13:.01}};
updateTrackClassification(reset,{{domainEvidence:decisiveSurface,
  priorDomainState:{{surfaceEstablished:true,airEstablished:false}}}});
console.log(JSON.stringify({{height50,height100,air1200,fastLow,transitions,
  reset:{{domain:reset.domain,classification:reset.classification,
    airStreak:reset._domainSwitchAirStreakWip13B14??0}}}}));
"""
    proc = subprocess.run(
        ["node"], input=program, text=True, capture_output=True, check=False)
    if proc.returncode:
        raise RuntimeError(f"NODE_COMPONENT_FAILED:{proc.stderr}")
    return json.loads(proc.stdout)


def run_browser_fixtures(raw: bytes) -> dict[str, Any]:
    errors: list[str] = []
    with sync_playwright() as playwright:
        browser = launch(playwright, False)
        page = load_fleet(
            browser, raw, own="CG_52_LATE_TICONDEROGA", errors=errors)
        result = page.evaluate(
            """()=>({
              unified:__NAVAL_SIM_DIAG__.runWip13b13UnifiedShipboardRadarFixture(),
              crossDomain:__NAVAL_SIM_DIAG__.runWip13b14CrossDomainAssociationFixture(),
              coreFailures:[...__CORE_SELFTEST_FAILURES__]
            })"""
        )
        browser.close()
    result["pageErrors"] = errors
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", type=Path, default=DEFAULT_HTML)
    parser.add_argument("--out", type=Path,
                        default=HERE / "COMPONENT_RESULTS.json")
    args = parser.parse_args()
    started = time.perf_counter()
    raw = args.html.read_bytes()
    util = load_packer()
    source = util.unpack(raw)
    numerical = run_exact_function_checks(util, source)
    browser = run_browser_fixtures(raw)

    update_scope = scope(util, source, "updateSensorTrackMeasurement")
    radar_scope = scope(util, source, "updateRadar")
    diff = (HERE / "changes.diff").read_text(encoding="utf-8")
    added = "\n".join(line[1:] for line in diff.splitlines()
                       if line.startswith("+") and not line.startswith("+++"))
    checks = {
        "surface50mNoiseNotAloft":
            numerical["height50"]["features"]["heightEvidenceM"] < 18
            and numerical["height50"]["candidateDomain"] != "AIR",
        "surface100mNoiseNotAloft":
            numerical["height100"]["features"]["heightEvidenceM"] < 18
            and numerical["height100"]["candidateDomain"] != "AIR",
        "true1200mAirRemainsAir":
            numerical["air1200"]["features"]["heightEvidenceM"] > 500
            and numerical["air1200"]["candidateDomain"] == "AIR",
        "fastLowAsmRemainsAir":
            numerical["fastLow"]["candidateDomain"] == "AIR"
            and numerical["fastLow"]["missile"]
            > numerical["fastLow"]["surface"],
        "airTransitionRequiresThree":
            [q["domain"] for q in numerical["transitions"][:2]]
            == ["SURFACE", "SURFACE"]
            and numerical["transitions"][2]["domain"] == "AIR",
        "surfaceEvidenceResetsAirStreak":
            numerical["reset"] == {
                "domain": "SURFACE", "classification": "SURFACE",
                "airStreak": 0},
        "classificationBeforeAirStamp":
            update_scope.index("updateTrackClassification(tr,")
            < update_scope.index("trackNoteAirObservationFC(tr)"),
        "surfaceEvidenceNeverSuppressed":
            "if(!(isSurfaceRadar&&trackHasAirObservationFC(tr)))" not in update_scope
            and "updateTrackClassification(tr," in update_scope,
        "surfacePathUses2dEkf":
            "trackEkfUpdateSurfaceRadar2D(tr,meas" in update_scope,
        "offlineReturnAfterAgingLoop":
            radar_scope.index("for(const [id,tr] of tracks)")
            < radar_scope.index("if(equipmentOffline)return;"),
        "noNewTruthAuthority": not any(token in added for token in (
            "truthObjectForTrack", "truthRefExposed", "assignedTargetTruth",
            "_truthObject", "_physicsKind")),
        "unifiedFixture": bool(browser["unified"]["pass"]),
        "crossDomainFixture": bool(browser["crossDomain"]["pass"]),
        "pageErrorsZero": not browser["pageErrors"],
    }
    report = {
        "schema": "AEGIS_TRACK_DOMAIN_MEM_A_COMPONENT_RESULTS_1",
        "candidate": args.html.name,
        "candidateSha256": hashlib.sha256(raw).hexdigest(),
        "mainSha256": hashlib.sha256(source.encode("utf-8")).hexdigest(),
        "numerical": numerical,
        "browser": browser,
        "checks": checks,
        "pass": all(checks.values()),
        "wallSeconds": time.perf_counter() - started,
        "truthUsedForDecision": False,
    }
    args.out.write_text(strict(report), encoding="utf-8")
    print(strict(report), end="")
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
