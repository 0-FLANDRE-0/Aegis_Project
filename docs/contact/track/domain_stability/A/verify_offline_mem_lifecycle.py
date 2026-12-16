#!/usr/bin/env python3
"""Stage-local proof that offline equipment does not freeze anonymous files.

This verifier does not patch or reimplement the product function.  It unpacks
``updateRadar`` byte-for-byte from the pinned SOV_D baseline and from the
TRACK_DOMAIN_MEM_A candidate, then executes each exact function in the same
minimal deterministic fixed-step environment.  Only dependencies outside the
function are controlled stubs.  No truth object or entity identifier is
provided to the function under test.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import subprocess
import time
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
BASELINE = ROOT / "Aegis_SIM_v48_WIP_SOV_D.html"
CANDIDATE = ROOT / "Aegis_SIM_v48_WIP_TRACK_DOMAIN_MEM_A.html"
PACKER = ROOT / "docs/contact/track/B/build.py"
DEFAULT_OUT = HERE / "OFFLINE_MEM_LIFECYCLE_RESULTS.json"
FIXED_DT = 1 / 60
FIXED_TICKS = 91


def strict(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2,
                      allow_nan=False, sort_keys=True) + "\n"


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def load_packer() -> Any:
    spec = importlib.util.spec_from_file_location(
        "track_domain_offline_mem_packer", PACKER)
    if spec is None or spec.loader is None:
        raise RuntimeError("PACKER_IMPORT_FAILED")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def unpack_update_radar(util: Any, path: Path) -> tuple[bytes, str, str]:
    raw = path.read_bytes()
    source = util.unpack(raw)
    start, end = util.scope_span(
        source, {"function": "updateRadar", "occurrence": 0})
    return raw, source, source[start:end]


def execute_exact_update_radar(function_source: str) -> dict[str, Any]:
    """Run the exact extracted function with controlled external contracts."""
    program = f"""
'use strict';
let emconActive=false;
let selectedLockId=null;
const radar={{pdTracking:false,mode:'TWS',angle:0,sweepOffset:0,
  trkQuality:1,trkBreakTimer:0,slaveGain:1}};
const aircraft={{x:()=>0,y:()=>0,_vx:0,_vy:0}};
const SENSOR_MODEL={{spy1dv:{{trackRevisitAsmS:.25,
  trackRevisitAircraftS:1,reacquireAfterMisses:2,hardMemAfterMisses:5}}}};
const TRACK_FILTER_MODEL={{dropPosSigmaM:50000}};
const counters={{equipmentOffline:0,setRadarHalfAngle:0,ekfInit:0,
  ekfPredict:0,seaImpact:0,quality:0,scheduler:0,simRandom:0,rand:0}};
const emission={{airSearch:false,surfaceSearch:false,pulseCount:17,
  lastEmissionTick:321}};
let simRngState=0x5a17c3e1>>>0;
function shipEquipmentOfflineV1(){{counters.equipmentOffline++;return true;}}
function setRadarHalfAngle(){{counters.setRadarHalfAngle++;}}
function trackEkfInit(tr){{counters.ekfInit++;tr._ekfInitialized=true;}}
function isInRadarSector(){{return true;}}
function trackKinematicThreatCue(){{return {{missileLike:false}};}}
function trackEkfPredict(tr,dt,mode){{counters.ekfPredict++;
  tr._predictedS=(tr._predictedS||0)+dt;tr._lastPredictMode={{...mode}};}}
function wip11cUpdateObservedSeaImpactTrack(){{counters.seaImpact++;}}
function trackRefreshDerivedQuality(tr){{counters.quality++;
  tr.trackQuality=Number.isFinite(tr.trackQuality)?tr.trackQuality:.8;}}
function trackCovarianceMetrics(){{return {{posSigmaM:100,velSigmaMps:2}};}}
function updateSpyScheduler(){{counters.scheduler++;emission.pulseCount++;}}
function simRandom(){{counters.simRandom++;simRngState=(Math.imul(
  simRngState,1664525)+1013904223)>>>0;return simRngState/4294967296;}}
function rand(a,b){{counters.rand++;return a+(b-a)*simRandom();}}
function trackIsDisplayable(){{return true;}}
function updateModeButtonLabel(){{}}
function notify(){{}}
function trackTruthDomainV27(){{throw new Error('TRUTH_PATH_REACHED');}}
function truthObjectForTrackV27(){{throw new Error('TRUTH_PATH_REACHED');}}
function spyTrackClosureMps(){{return 0;}}
function clamp(x,a,b){{return Math.max(a,Math.min(b,x));}}
function deg(x){{return x*Math.PI/180;}}
function angNorm(x){{while(x>Math.PI)x-=2*Math.PI;
  while(x<-Math.PI)x+=2*Math.PI;return x;}}

const tracks=new Map([
  ['ANON-SURVIVOR',{{id:'ANON-SURVIVOR',ttl:1.5,sensorAge:.25,
    age:.4,lastUpdateSeen:false,confirmed:true,trackQuality:.8,
    _spyExpectedRevisitS:10,_spyDwellFailed:false,
    _spyConsecutiveDwellMisses:0,_belowHorizon:false}}],
  ['ANON-EXPIRING',{{id:'ANON-EXPIRING',ttl:.025,sensorAge:1,
    age:.2,lastUpdateSeen:false,confirmed:false,trackQuality:.6,
    _spyExpectedRevisitS:10,_spyDwellFailed:false,
    _spyConsecutiveDwellMisses:0,_belowHorizon:false}}]
]);

{function_source}

const clean=n=>Number.isFinite(n)?Number(n.toFixed(12)):n;
const snapshot=()=>({{
  count:tracks.size,
  tracks:[...tracks.values()].map(tr=>({{
    id:tr.id,ttl:clean(tr.ttl),sensorAge:clean(tr.sensorAge),
    age:clean(tr.age),predictedS:clean(tr._predictedS||0),
    lifecycle:tr.trackLifecycle||null
  }})).sort((a,b)=>a.id.localeCompare(b.id)),
  radar:JSON.parse(JSON.stringify(radar)),
  emission:JSON.parse(JSON.stringify(emission)),
  simRngState,
  counters:JSON.parse(JSON.stringify(counters))
}});
const timeline=[{{tick:0,state:snapshot()}}];
for(let tick=1;tick<={FIXED_TICKS};tick++){{
  updateRadar({FIXED_DT!r});
  if(tick===1||tick===2||tick===30||tick==={FIXED_TICKS})
    timeline.push({{tick,state:snapshot()}});
}}
console.log(JSON.stringify({{timeline,final:snapshot()}}));
"""
    proc = subprocess.run(
        ["node"], input=program, text=True, capture_output=True,
        check=False, timeout=30)
    if proc.returncode:
        raise RuntimeError(
            f"EXACT_UPDATE_RADAR_NODE_FAILED:{proc.returncode}:"
            f"{proc.stderr.strip()}")
    return json.loads(proc.stdout)


def state_at(run: dict[str, Any], tick: int) -> dict[str, Any]:
    return next(item["state"] for item in run["timeline"]
                if item["tick"] == tick)


def track_at(state: dict[str, Any], track_id: str) -> dict[str, Any] | None:
    return next((tr for tr in state["tracks"] if tr["id"] == track_id), None)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, default=CANDIDATE)
    parser.add_argument("--baseline", type=Path, default=BASELINE)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    started = time.perf_counter()

    util = load_packer()
    base_raw, base_main, base_fn = unpack_update_radar(util, args.baseline)
    cand_raw, cand_main, cand_fn = unpack_update_radar(util, args.candidate)
    baseline = execute_exact_update_radar(base_fn)
    candidate = execute_exact_update_radar(cand_fn)

    b0, b91 = state_at(baseline, 0), state_at(baseline, FIXED_TICKS)
    c0 = state_at(candidate, 0)
    c1 = state_at(candidate, 1)
    c2 = state_at(candidate, 2)
    c30 = state_at(candidate, 30)
    c91 = state_at(candidate, FIXED_TICKS)
    b_survivor_0 = track_at(b0, "ANON-SURVIVOR")
    b_survivor_91 = track_at(b91, "ANON-SURVIVOR")
    c_survivor_0 = track_at(c0, "ANON-SURVIVOR")
    c_survivor_1 = track_at(c1, "ANON-SURVIVOR")
    c_survivor_30 = track_at(c30, "ANON-SURVIVOR")

    checks = {
        "candidateUsesChangedExactFunction": base_fn != cand_fn,
        "baselineFreezesOfflineFiles":
            b0["tracks"] == b91["tracks"] and b0["count"] == b91["count"] == 2,
        "candidateTtlAgesOneFixedTick":
            c_survivor_0 is not None and c_survivor_1 is not None
            and abs((c_survivor_0["ttl"] - c_survivor_1["ttl"])
                    - FIXED_DT) < 1e-9,
        "candidateSensorAgeAdvancesOneFixedTick":
            c_survivor_0 is not None and c_survivor_1 is not None
            and abs((c_survivor_1["sensorAge"] - c_survivor_0["sensorAge"])
                    - FIXED_DT) < 1e-9,
        "shortTtlFileDeletedAtSecondTick":
            track_at(c1, "ANON-EXPIRING") is not None
            and track_at(c2, "ANON-EXPIRING") is None,
        "survivorCoastsForThirtyTicks":
            c_survivor_30 is not None
            and abs(c_survivor_30["ttl"] - 1.0) < 1e-9
            and abs(c_survivor_30["sensorAge"] - .75) < 1e-9
            and abs(c_survivor_30["age"] - .9) < 1e-9,
        "hardTtlEventuallyDeletesAll": c91["count"] == 0,
        "offlineDoesNotScheduleOrEmit":
            c91["counters"]["scheduler"] == 0
            and c91["counters"]["setRadarHalfAngle"] == 0
            and c91["emission"] == c0["emission"],
        "offlineDoesNotConsumeRng":
            c91["simRngState"] == c0["simRngState"]
            and c91["counters"]["simRandom"] == 0
            and c91["counters"]["rand"] == 0,
        "radarControlStateUnchanged": c91["radar"] == c0["radar"],
        "predictionActuallyExecutedBeforeOfflineReturn":
            c30["counters"]["ekfPredict"] > 0
            and c30["counters"]["quality"] > 0,
        "noTruthContractInHarness":
            "truth" not in json.dumps(candidate, sort_keys=True).lower(),
    }
    report = {
        "schema": "AEGIS_TRACK_DOMAIN_MEM_A_OFFLINE_LIFECYCLE_RESULTS_1",
        "method": {
            "kind": "EXACT_UNPACKED_FUNCTION_CONTROLLED_STUBS",
            "fixedDtS": FIXED_DT,
            "fixedTicks": FIXED_TICKS,
            "productCoreEdited": False,
            "manifestEdited": False,
            "truthObjectProvided": False,
            "notes": [
                "updateRadar is unpacked and executed verbatim from each HTML",
                "only external dependencies are deterministic controlled stubs",
                "baseline and candidate receive byte-identical initial track state",
            ],
        },
        "baseline": {
            "file": args.baseline.name,
            "htmlSha256": sha256(base_raw),
            "mainSha256": sha256(base_main.encode("utf-8")),
            "updateRadarSha256": sha256(base_fn.encode("utf-8")),
            "run": baseline,
        },
        "candidate": {
            "file": args.candidate.name,
            "htmlSha256": sha256(cand_raw),
            "mainSha256": sha256(cand_main.encode("utf-8")),
            "updateRadarSha256": sha256(cand_fn.encode("utf-8")),
            "run": candidate,
        },
        "checks": checks,
        "pass": all(checks.values()),
        "wallSeconds": time.perf_counter() - started,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(strict(report), encoding="utf-8")
    print(strict(report), end="")
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
