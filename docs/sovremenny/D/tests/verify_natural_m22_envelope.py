#!/usr/bin/env python3
"""Within-envelope M-22 integration gate using an untracked ASM fixture.

The default fixture creates one native Kh-35U flight object but does *not*
create or refresh a track.  The defending Project 956 is offset 300 m from the
missile's aim point, so its own MR-710 must measure the inbound target before
the narrow AUTO adapter can queue an M-22.  From that point the production
launcher, radio-correction link, 3R90 illumination, SARH receiver, fuze and
damage path run on ordinary fixed ticks.

This is deliberately reported as an integration fixture rather than a fully
natural enemy-aircraft sortie.  ``spawnRealKh32Regression`` instantiates the
real Kh-32 state machine directly and ``createUndetectedAsmFixture`` creates a
slower native hostile-ASM flight object.  Neither helper creates or refreshes
a track, unlike ``wip119DiagSpawnRealAsms`` and its seeded-measurement helper
``_wip75SyncTrack``.

The test may therefore be run twice without changing product code:

* ``--fixture kh35`` is the slower, clean within-envelope control.
* ``--fixture kh32`` is a high-altitude stress case whose late natural
  detection/short time-to-impact is retained as diagnostic evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_natural_m22 as natural  # noqa: E402


SOV_ID = natural.SOV_ID
SEED = natural.SEED
SAMPLE_TICKS = 30
MAX_TICKS = 18_000


def strict(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2,
                      allow_nan=False, sort_keys=True) + "\n"


def setup_fixture(page: Any, fixture: str, range_km: float,
                  launch_alt_m: float, speed_mps: float,
                  offset_m: float) -> dict[str, Any]:
    return page.evaluate(
        """({id,fixture,rangeKm,launchAltM,speedMps,offsetM})=>{
          const d=__NAVAL_SIM_DIAG__,own=__AEGIS_ACTIVE_SHIP_RUNTIME__,
            r=__AEGIS_ENGAGEMENT_RUNTIME__.ships.get(id);
          if(!r||!__SOV_D__.snapshot(id))return {ok:false,reason:'SOV_D_RUNTIME_MISSING'};
          d.setEmcon(false);
          for(const ship of [own,r]){
            ship.dynamics.haltHorizontalContact();
            Object.assign(ship.navigation,{speed:0,targetSpeedKt:0,rudder:0,targetRudder:0,
              manualSpeedV15:true,manualRudderV15:true,vx:0,vy:0,worldPoseDtS:0});
          }
          own.navigation.positionWorld={x:0,y:0};
          own.navigation.previousPositionWorld={x:0,y:0};
          own.navigation.heading=own.navigation.previousHeadingWorld=0;
          // The ASM is aimed at ownship.  The configured lateral offset makes
          // it a strict self-defence CPA for the SOV without overlapping hulls.
          // Runtime conversion is 0.0038 world units per metre; the helper is
          // lexical in the packed module and not a window property.
          r.navigation.positionWorld={x:0,y:offsetM*.0038};
          r.navigation.previousPositionWorld={...r.navigation.positionWorld};
          r.navigation.heading=r.navigation.previousHeadingWorld=0;
          const initialStep=d.stepTicks(120);
          const beforeTracks=[...r.combatSystem.trackManager.tracks.values()].length;
          const asmId=fixture==='kh35'
            ?d.createUndetectedAsmFixture({label:'Kh-35U',rangeKm,
              altM:launchAltM,speedMps,bearingDeg:0})
            :d.spawnRealKh32Regression({rangeKm,launchAltM,
              carrierSpeedMps:speedMps,bearingDeg:0});
          const afterTracks=[...r.combatSystem.trackManager.tracks.values()].length;
          const asm=d.trackingTruthAudit().asm.find(q=>q.id===asmId)??null;
          return {ok:Number.isInteger(asmId),asmId,beforeTracks,
            afterTracks,initialStep,spawnStep:initialStep,asm,
            defenseMode:r.weapons.executionD.defenseE?.mode??null,
            initial:__SOV_D__.snapshot(id)};
        }""",
        {"id": SOV_ID, "fixture": fixture, "rangeKm": range_km,
         "launchAltM": launch_alt_m, "speedMps": speed_mps,
         "offsetM": offset_m},
    )


def sample(page: Any, ticks: int) -> dict[str, Any]:
    return page.evaluate(
        """({id,ticks})=>{
          const d=__NAVAL_SIM_DIAG__,step=d.stepTicks(ticks),
            toM=value=>Number(value||0)/.0038,
            toMps=value=>Number(value||0)/.0038,
            toDeg=value=>Number(value||0)*180/Math.PI;
          const r=__AEGIS_ENGAGEMENT_RUNTIME__.ships.get(id),s=__SOV_D__.snapshot(id);
          const audit=d.trackingTruthAudit(),asm=audit.asm[0]??null;
          const shipPoint={xM:toM(r.navigation.positionWorld.x),
            yM:toM(r.navigation.positionWorld.y),zM:0};
          const internal=(r.weapons.executionD.sam??[])
            .filter(q=>q?._m22OwnerRuntimeD===r).map(q=>({
              id:q.id,dead:!!q.dead,alive:q.alive!==false,lifeS:Number(q.life??0),
              state:q.state??null,sarhState:q._v1SarhState??null,
              deathReason:q._deathReason??null,proxDetonated:!!q.proxDetonated,
              proxArmed:!!q.proxArmed,missedTarget:!!q.missedTarget,
              closestM:Number.isFinite(q._everClosest)?q._everClosest*1000:null,
              fuzeBurstMissM:Number.isFinite(q._fuzeBurstMissM)?q._fuzeBurstMissM:null,
              fuzeReason:q._fuzeTriggerReason??q._fuzeStage2TerminalReason??null,
              travelM:Number(q._m22TravelM_D??0),xM:toM(q.x??0),
              yM:toM(q.y??0),zM:Number(q.z??0),
              speedMps:Math.hypot(toMps(q.vx??0),
                toMps(q.vy??0),Number(q.vz??0)),
              headingDeg:toDeg(q.velAngle??q.heading??0),
              pitchDeg:toDeg(q.velPitch??q.pitch??0),
              guidancePhase:q._v1GuidancePhase??null,
              terminalActive:!!q._v1TerminalActive,
              launchPoint:q._launchPointD?{...q._launchPointD}:null,
              launchDirection:q._launchDirectionD?{...q._launchDirectionD}:null,
              launcherId:q._m22LauncherIdD??null,directorId:q._m22DirectorIdD??null,
              rfMode:q._sarhRfSeeker?.mode??null,
              rfTrackValid:!!q._sarhRfSeeker?.trackValid,
              rfRawEchoes:Number(q._sarhRfSeeker?.lastRawEchoCount??0),
              rfCandidates:Number(q._sarhRfSeeker?.lastCandidateCount??0),
              rfSnr:Number(q._sarhRfSeeker?.lastSnr??0),
              linkRx:Number(q._weaponLinkB3?.uplink?.rxSeq??0),
              linkTx:Number(q._weaponLinkB3?.uplink?.txSeq??0),
              legacyApnActive:!!(q._wip79KappaActive||q._energyRateLimited||
                q._legacyApnActive||q._sm2HighShelfActive),
              targetSource:q._v1TargetState?.source??null,
              estimatedTargetM:q._v1TargetState?.posM?{...q._v1TargetState.posM}:null,
              posthocTruthTargetRangeM:asm?Math.hypot(
                toM((q.x??0)-asm.x),toM((q.y??0)-asm.y),
                Number(q.z??0)-Number(asm.z??0)):null
            }));
          const tracks=[...r.combatSystem.trackManager.tracks.values()].map(q=>({
            trackId:q.trackId,classification:q.classification,domain:q.domain,
            confirmed:!!q.confirmed,source:q.sensorSource,ageS:q.sensorAge,
            xM:toM(q.x),yM:toM(q.y),zM:q.z,
            vxMps:toMps(q.vx),vyMps:toMps(q.vy),vzMps:q.vz,
            identity:q.identity??q._operatorIdentity??null
          }));
          // Dedicated post-hoc truth audit is confined to pass/fail accounting;
          // no value from it is fed to sensing, AUTO authority or guidance.
          const asms=audit.asm.map(q=>({id:q.id,label:q.label,
            alive:!!q.alive,deathReason:q.deathReason??null,
            xM:toM(q.x),yM:toM(q.y),zM:q.z??null,
            vxMps:toMps(q.vx??0),vyMps:toMps(q.vy??0),
            vzMps:q.vz??0,sovRangeM:Math.hypot(toM(q.x)-shipPoint.xM,
              toM(q.y)-shipPoint.yM,(q.z??0)-shipPoint.zM)}));
          const tracked=tracks.filter(q=>String(q.source??'').startsWith('MR710'));
          const autoState=r.weapons.executionD?.sovM22D?.autoDefenceD??null;
          return {step,timeS:step/60,shipPoint,
            sov:s,internal,tracks,asms,
            autoDefence:autoState?JSON.parse(JSON.stringify(autoState)):null,
            mr710Tracks:tracked,asmFlight:d.asmFlightAudit(),
            playerDamage:d.wip101ShipStatus(),
            physical:__SHIP_EMITTERS_A__.physical().filter(q=>q.owner===id),
            esm:__ESM_A__.snapshot().contacts,
            core:[...__CORE_SELFTEST_FAILURES__],
            faults:[__WIP125_DIAG__.wip150RuntimeFault(),
              __WIP125_DIAG__.wip150PresentationFault()]};
        }""",
        {"id": SOV_ID, "ticks": ticks},
    )


def run_scene(browser: Any, raw: bytes, errors: list[str], fixture: str,
              range_km: float, launch_alt_m: float, speed_mps: float,
              offset_m: float) -> dict[str, Any]:
    page = natural.open_scene(browser, raw, errors)
    setup = setup_fixture(page, fixture, range_km, launch_alt_m, speed_mps,
                          offset_m)
    seen = {
        "mr710Track": False, "autoQueue": False, "mr90Assigned": False,
        "m22Launch": False, "radioCorrection": False, "sarhSearch": False,
        "sarhAcquire": False, "sarhTrack": False, "physicalEcho": False,
        "acceptedCandidate": False, "mr90Emission": False,
        "legacyGuidanceActive": False, "maxLinkRx": 0, "maxLinkTx": 0,
        "maxRawEchoes": 0, "maxCandidates": 0, "maxSnr": 0,
        "asmObserved": False, "asmRetiredAfterObservation": False,
        "m22ProxDetonation": False,
    }
    transitions: list[dict[str, Any]] = []
    last_signature: tuple[Any, ...] | None = None
    final: dict[str, Any] | None = None
    telemetry: list[dict[str, Any]] = []
    first_steps: dict[str, int | None] = {
        "mr710Track": None, "autoQueue": None, "m22Launch": None,
        "radioCorrection": None, "sarhTrack": None, "asmRetired": None,
        "m22Terminal": None,
    }
    asm_was_observed = False
    for _ in range(0, MAX_TICKS, SAMPLE_TICKS):
        row = sample(page, SAMPLE_TICKS)
        events = row["sov"].get("events", [])
        kinds = {event.get("type") for event in events}
        seen["mr710Track"] |= any(q.get("confirmed") and
            str(q.get("source", "")).startswith("MR710") for q in row["tracks"])
        seen["autoQueue"] |= "M22_AUTO_RELEASE_QUEUED" in kinds
        seen["mr90Assigned"] |= "MR90_TARGET_ASSIGNED" in kinds
        seen["m22Launch"] |= "M22_9M38_LAUNCHED" in kinds
        seen["radioCorrection"] |= any(q["linkRx"] > 0 for q in row["internal"])
        seen["sarhSearch"] |= any(q["sarhState"] == "SEARCH" for q in row["internal"])
        seen["sarhAcquire"] |= any(q["sarhState"] in {"ACQUIRE", "REACQUIRE"}
                                    for q in row["internal"])
        seen["sarhTrack"] |= any(q["sarhState"] == "TRACK" for q in row["internal"])
        seen["physicalEcho"] |= any(q["rfRawEchoes"] > 0 for q in row["internal"])
        seen["acceptedCandidate"] |= any(q["rfCandidates"] > 0 for q in row["internal"])
        seen["mr90Emission"] |= any(q.get("emissionActive")
                                      for q in row["sov"].get("directors", []))
        seen["legacyGuidanceActive"] |= any(q["legacyApnActive"] for q in row["internal"])
        seen["m22ProxDetonation"] |= any(q["proxDetonated"] for q in row["internal"])
        if row["asms"]:
            asm_was_observed = True
            seen["asmObserved"] = True
        elif asm_was_observed:
            seen["asmRetiredAfterObservation"] = True
        step = int(row["step"])
        for key, condition in (
            ("mr710Track", seen["mr710Track"]),
            ("autoQueue", seen["autoQueue"]),
            ("m22Launch", seen["m22Launch"]),
            ("radioCorrection", seen["radioCorrection"]),
            ("sarhTrack", seen["sarhTrack"]),
            ("asmRetired", seen["asmRetiredAfterObservation"]),
            ("m22Terminal", any(q["dead"] for q in row["internal"])),
        ):
            if condition and first_steps[key] is None:
                first_steps[key] = step
        for q in row["internal"]:
            seen["maxLinkRx"] = max(seen["maxLinkRx"], q["linkRx"])
            seen["maxLinkTx"] = max(seen["maxLinkTx"], q["linkTx"])
            seen["maxRawEchoes"] = max(seen["maxRawEchoes"], q["rfRawEchoes"])
            seen["maxCandidates"] = max(seen["maxCandidates"], q["rfCandidates"])
            seen["maxSnr"] = max(seen["maxSnr"], q["rfSnr"])
        sig = (row["sov"]["inventory"]["launched"],
               tuple((q["id"], q["alive"], q["deathReason"]) for q in row["asms"]),
               tuple((q["id"], q["dead"], q["deathReason"], q["sarhState"])
                     for q in row["internal"]))
        if sig != last_signature:
            transitions.append({"step": row["step"], "inventory": row["sov"]["inventory"],
                                "asms": row["asms"], "m22": row["internal"]})
            last_signature = sig
        # 2 Hz compact trajectory.  Truth-relative fields are post-hoc audit
        # only and never feed the product track, AUTO gate or guidance.
        telemetry.append({"step": row["step"], "timeS": row["timeS"],
                          "asms": row["asms"], "asmFlight": row["asmFlight"],
                          "mr710Tracks": row["mr710Tracks"],
                          "autoDefence": row["autoDefence"],
                          "m22": row["internal"],
                          "directors": row["sov"].get("directors", []),
                          "launchers": row["sov"].get("launchers", []),
                          "playerDamage": row["playerDamage"]})
        final = row
        live_m22 = any(not q["dead"] and q["alive"] for q in row["internal"])
        # The gameplay array removes retired hostile ASMs.  Stop after that
        # retirement and after every launched M-22 has reached a terminal state.
        if seen["asmRetiredAfterObservation"] and seen["m22Launch"] and not live_m22:
            final = sample(page, 30)
            break
    page.close()
    assert final is not None
    return {"setup": setup, "seen": seen, "firstSteps": first_steps,
            "telemetry": telemetry, "transitions": transitions, "final": final}


def signature(scene: dict[str, Any]) -> dict[str, Any]:
    final = scene["final"]
    return {"seen": scene["seen"], "inventory": final["sov"]["inventory"],
            "events": final["sov"]["events"], "terminal": final["sov"].get("terminalResults", []),
            "asms": final["asms"]}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("html", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--single", action="store_true")
    parser.add_argument("--fixture", choices=("kh32", "kh35"), default="kh35")
    parser.add_argument("--range-km", type=float, default=12)
    parser.add_argument("--launch-alt-m", type=float, default=500)
    parser.add_argument("--speed-mps", type=float, default=260)
    parser.add_argument("--offset-m", type=float, default=300)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    raw = args.html.read_bytes()
    errors: list[str] = []
    with sync_playwright() as playwright:
        browser = natural.launch(playwright, False)
        scene = run_scene(browser, raw, errors, args.fixture, args.range_km,
                          args.launch_alt_m, args.speed_mps, args.offset_m)
        repeat = None if args.single else run_scene(browser, raw, errors, args.fixture,
                                                     args.range_km,
                                                     args.launch_alt_m, args.speed_mps,
                                                     args.offset_m)
        browser.close()

    seen, final = scene["seen"], scene["final"]
    terminal = final["sov"].get("terminalResults", [])
    checks = {
        "pageErrors": not errors,
        "runtime": bool(scene["setup"].get("ok")),
        "fixtureStartsWithoutSeededTrack": scene["setup"].get("beforeTracks") == 0
            and scene["setup"].get("afterTracks") == 0,
        "noSyntheticTestTrackObserved": not any(
            str(q.get("source", "")).upper() == "TEST"
            for row in scene["telemetry"] for q in row["mr710Tracks"]),
        "naturalMr710Track": seen["mr710Track"],
        "autoQueue": seen["autoQueue"],
        "mr90Assigned": seen["mr90Assigned"],
        "real9M38Release": seen["m22Launch"],
        "radioCorrectionRx": seen["radioCorrection"] and seen["maxLinkRx"] > 0,
        "mr90PhysicalEmission": seen["mr90Emission"],
        "sarhAcquire": seen["sarhAcquire"],
        "sarhTrack": seen["sarhTrack"],
        "sarhPhysicalEcho": seen["physicalEcho"],
        "sarhAcceptedCandidate": seen["acceptedCandidate"],
        "m22TerminalOutcome": seen["m22ProxDetonation"] or bool(terminal),
        "hostileAsmRetired": seen["asmRetiredAfterObservation"],
        "legacySmGuidanceInactive": not seen["legacyGuidanceActive"],
        "snapshotNoTruth": final["sov"].get("truthFieldsExposed") is False,
        "faultFree": not final["core"] and all(q is None for q in final["faults"]),
        "fixedSeedRepeatExact": repeat is None or strict(signature(scene)) == strict(signature(repeat)),
    }
    report = {
        "schema": "AEGIS_SOV_D_M22_WITHIN_ENVELOPE_INTEGRATION_2",
        "pass": all(checks.values()),
        "candidate": {"file": args.html.name, "bytes": len(raw),
                      "sha256": hashlib.sha256(raw).hexdigest()},
        "seed": SEED,
        "scenario": {
            "fixture": ("REAL_KH32_FLIGHT_STATE_MACHINE_NO_TRACK_INJECTION"
                        if args.fixture == "kh32" else
                        "UNDETECTED_KH35_NATIVE_ASM_NO_TRACK_INJECTION"),
            "rangeKm": args.range_km, "launchAltitudeM": args.launch_alt_m,
            "speedMps": args.speed_mps,
            "sovLateralOffsetM": args.offset_m,
            "fixedTickHz": 60,
            "authority": "NATIVE_MR710_TRACK__AUTO_M22__RADIO_CORRECTION__MR90_SARH",
            "trackOrMeasurementInjectionUsed": False,
            "fullyNaturalEnemyAircraftSortie": False,
        },
        "checks": checks, "scene": scene,
        "repeatSignature": None if repeat is None else signature(repeat),
        "errors": errors,
    }
    (args.out / f"natural-m22-{args.fixture}-envelope.json").write_text(
        strict(report), encoding="utf-8")
    print(json.dumps({"pass": report["pass"], "checks": len(checks),
                      "failed": [key for key, value in checks.items() if not value],
                      "seen": seen, "errors": errors}, ensure_ascii=False), flush=True)
    raise SystemExit(0 if report["pass"] else 1)


if __name__ == "__main__":
    main()
