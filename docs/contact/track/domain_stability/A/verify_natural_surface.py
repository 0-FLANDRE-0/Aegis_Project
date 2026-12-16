#!/usr/bin/env python3
"""Natural CG/DDG surface-domain stability at 20/50/90 km.

The test deploys a physical Sovremenny and moves the two ship runtimes before
simulation begins.  It never inserts a track or a sensor measurement.  The
known scenario position is used only after each step to select the nearest
displayed track for scoring.  Lack of a track beyond the RF horizon is
reported as UNOBSERVED rather than converted into an artificial detection.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
DEFAULT_HTML = ROOT / "Aegis_SIM_v48_WIP_TRACK_DOMAIN_MEM_A.html"
sys.path.insert(0, str(ROOT / "docs/helicopter/H"))
from browser import launch, load_fleet  # noqa: E402


OWN_PROFILES = ("CG_52_LATE_TICONDEROGA", "DDG_119_LATE_FLIGHT_IIA")
RANGES_KM = (20, 50, 90)
SOV_ID = "SHIP_SCENARIO_ENEMY_A"


def strict(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2,
                      allow_nan=False, sort_keys=True) + "\n"


def configure(page: Any, range_km: int) -> dict[str, Any]:
    return page.evaluate(
        """({id,rangeM})=>{
          const d=__NAVAL_SIM_DIAG__,own=__AEGIS_ACTIVE_SHIP_RUNTIME__,
            enemy=__AEGIS_ENGAGEMENT_RUNTIME__.ships.get(id);
          if(!enemy)return {ok:false,reason:'ENEMY_RUNTIME_MISSING'};
          d.setTerrainDiagBypass(true);d.setEmcon(false);
          d.wip13a3SetManualWeather({hsM:0,windSpeedMps:0,precipitation01:0});
          for(const ship of [own,enemy]){
            ship.dynamics.haltHorizontalContact();
            Object.assign(ship.navigation,{speed:0,targetSpeedKt:0,rudder:0,
              targetRudder:0,manualSpeedV15:true,manualRudderV15:true,
              vx:0,vy:0,worldPoseDtS:0});
          }
          own.navigation.positionWorld={x:0,y:0};
          own.navigation.previousPositionWorld={x:0,y:0};
          own.navigation.heading=own.navigation.previousHeadingWorld=Math.PI/2;
          enemy.navigation.positionWorld={x:0,y:rangeM*.0038};
          enemy.navigation.previousPositionWorld={...enemy.navigation.positionWorld};
          enemy.navigation.heading=enemy.navigation.previousHeadingWorld=0;
          d.stepTicks(120);
          return {ok:true,ownProfile:own.profileId,enemyProfile:enemy.profileId,
            expectedM:{x:0,y:rangeM}};
        }""",
        {"id": SOV_ID, "rangeM": range_km * 1000},
    )


def sample(page: Any, range_km: int, ticks: int, hostile_id: int | None) -> dict[str, Any]:
    return page.evaluate(
        """({rangeM,ticks,hostileId})=>{
          const d=__NAVAL_SIM_DIAG__;d.stepTicks(ticks);
          const alias=d.wip13b14CrossDomainAliasAudit(),sensor=d.sensorAudit(),
            expected={x:0,y:rangeM};
          const scored=alias.rows.map(q=>({...q,
            errorM:Math.hypot(q.xM-expected.x,q.yM-expected.y)}))
            .sort((a,b)=>a.errorM-b.errorM);
          const candidate=scored[0]?.errorM<=3000?scored[0]:null;
          const detail=candidate?sensor.tracks.find(q=>q.id===candidate.trackId)??null:null;
          let identity=null,gate=null;
          if(candidate&&detail?.confirmed){
            if(hostileId!==candidate.trackId)
              identity=d.a3SetOperatorIdentity(candidate.trackId,'HOSTILE');
            gate=__HARPOON_DIAG_A__.gate(candidate.trackId);
          }
          return {timeS:d.observerSnapshotC().worldTimeS,candidate,detail,identity,gate,
            near:scored.filter(q=>q.errorM<=3000),suspectPairs:alias.suspectPairs,
            coreFailures:[...__CORE_SELFTEST_FAILURES__]};
        }""",
        {"rangeM": range_km * 1000, "ticks": ticks,
         "hostileId": hostile_id},
    )


def run_case(browser: Any, raw: bytes, own: str, range_km: int,
             wait_s: int, hold_s: int) -> dict[str, Any]:
    errors: list[str] = []
    page = load_fleet(browser, raw, own=own, enemy="SOVREMENNY_956",
                      errors=errors)
    setup = configure(page, range_km)
    rows: list[dict[str, Any]] = []
    established_id: int | None = None
    established_at: int | None = None
    steps = 0
    max_ticks = (wait_s + hold_s) * 60
    while steps < max_ticks:
        row = sample(page, range_km, 60, established_id)
        rows.append(row)
        steps += 60
        q = row.get("candidate")
        detail = row.get("detail") or {}
        if (established_id is None and q and detail.get("confirmed")
                and q.get("classification") == "SURFACE"
                and q.get("domain") == "SURFACE"):
            established_id = q["trackId"]
            established_at = steps
        if established_at is not None and steps - established_at >= hold_s * 60:
            break
    page.close()

    after = rows[(established_at // 60 - 1) if established_at else len(rows):]
    near_rows = [q for row in rows for q in row.get("near", [])]
    false_air = [q for q in near_rows if q.get("domain") == "AIR"
                 or q.get("classification") in ("AIR", "ASM")]
    if established_id is not None:
        stable_rows = [row for row in after if row.get("candidate")]
        stable = bool(stable_rows) and all(
            row["candidate"]["trackId"] == established_id
            and row["candidate"]["domain"] == "SURFACE"
            and row["candidate"]["classification"] == "SURFACE"
            for row in stable_rows)
        gate_reasons = [row["gate"].get("reason") for row in stable_rows
                        if row.get("gate")]
        outcome = "OBSERVED_STABLE" if stable else "OBSERVED_UNSTABLE"
        pass_case = stable and "NOT_SURFACE_TRACK" not in gate_reasons
    else:
        stable_rows = []
        gate_reasons = []
        outcome = "UNOBSERVED_NO_FALSE_AIR" if not false_air else "FALSE_AIR_ONLY"
        pass_case = not false_air
    return {
        "ownProfile": own, "rangeKm": range_km, "setup": setup,
        "outcome": outcome, "pass": pass_case,
        "establishedTrackId": established_id,
        "establishedAtS": (established_at / 60 if established_at else None),
        "sampleSeconds": steps / 60,
        "stableSamples": len(stable_rows),
        "gateReasons": sorted(set(q for q in gate_reasons if q)),
        "notSurfaceGateCount": gate_reasons.count("NOT_SURFACE_TRACK"),
        "nearTrackIds": sorted(set(q["trackId"] for q in near_rows)),
        "falseAirRows": false_air,
        "suspectPairs": [q for row in rows for q in row.get("suspectPairs", [])],
        "pageErrors": errors,
        "coreFailures": sorted(set(q for row in rows
                                   for q in row.get("coreFailures", []))),
        "timeline": rows,
        "truthUsedForDecision": False,
        "scenarioPositionUsedForPostRunScoringOnly": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", type=Path, default=DEFAULT_HTML)
    parser.add_argument("--out", type=Path,
                        default=HERE / "NATURAL_SURFACE_RESULTS.json")
    parser.add_argument("--wait-seconds", type=int, default=60)
    parser.add_argument("--hold-seconds", type=int, default=20)
    parser.add_argument("--profiles", default=",".join(OWN_PROFILES),
                        help="comma-separated own-ship profile ids")
    parser.add_argument("--ranges", default=",".join(map(str, RANGES_KM)),
                        help="comma-separated ranges in km")
    args = parser.parse_args()
    raw = args.html.read_bytes()
    started = time.perf_counter()
    profiles = tuple(q.strip() for q in args.profiles.split(",") if q.strip())
    ranges = tuple(int(q.strip()) for q in args.ranges.split(",") if q.strip())
    if not profiles or not ranges:
        raise SystemExit("NONEMPTY_PROFILES_AND_RANGES_REQUIRED")
    cases: list[dict[str, Any]] = []
    with sync_playwright() as playwright:
        browser = launch(playwright, False)
        for own in profiles:
            for range_km in ranges:
                case = run_case(browser, raw, own, range_km,
                                args.wait_seconds, args.hold_seconds)
                cases.append(case)
                print(f"{own} {range_km}km {case['outcome']}", flush=True)
        browser.close()
    observed = [q for q in cases if q["establishedTrackId"] is not None]
    checks = {
        "allCasesBounded": len(cases) == len(profiles) * len(ranges),
        "allObservedStable": all(q["outcome"] == "OBSERVED_STABLE"
                                 for q in observed),
        "noNotSurfaceGateAfterEstablishment":
            all(q["notSurfaceGateCount"] == 0 for q in observed),
        "noFalseAirOnlyCase": all(q["outcome"] != "FALSE_AIR_ONLY"
                                  for q in cases),
        "pageErrorsZero": all(not q["pageErrors"] for q in cases),
        "coreFailuresZero": all(not q["coreFailures"] for q in cases),
        "atLeastOneNaturalObservationPerShip": all(
            any(q["ownProfile"] == own and q["establishedTrackId"] is not None
                for q in cases) for own in profiles),
    }
    report = {
        "schema": "AEGIS_TRACK_DOMAIN_MEM_A_NATURAL_SURFACE_RESULTS_1",
        "candidate": args.html.name,
        "candidateSha256": hashlib.sha256(raw).hexdigest(),
        "conditions": {"profiles": list(profiles),
                       "rangesKm": list(ranges),
                       "waitSeconds": args.wait_seconds,
                       "holdSeconds": args.hold_seconds,
                       "weather": "CALM", "target": "SOVREMENNY_956"},
        "cases": cases,
        "checks": checks,
        "observedCases": len(observed),
        "unobservedCases": len(cases) - len(observed),
        "pass": all(checks.values()),
        "wallSeconds": time.perf_counter() - started,
        "truthUsedForDecision": False,
    }
    args.out.write_text(strict(report), encoding="utf-8")
    print(strict({k: report[k] for k in (
        "schema", "candidate", "candidateSha256", "checks",
        "observedCases", "unobservedCases", "pass", "wallSeconds")}), end="")
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
