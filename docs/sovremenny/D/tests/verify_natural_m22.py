#!/usr/bin/env python3
"""Natural CG Harpoon -> MR-710 -> M-22/3R90/9M38 combat gate.

This is an observer-driven integration test.  It places and stops the two
ships, waits for the player's own surface radar to create a track, identifies
that observed track, and fires through the installed Harpoon command path.  It
does not insert a track, a sensor measurement, an M-22 command, an intercept,
or a terminal result.  The defending Sovremenny must discover the flying
Harpoon with its own sensor and autonomously complete the engagement.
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
sys.path.insert(0, str(ROOT / "docs/helicopter/H"))
from browser import launch  # noqa: E402


SOV_ID = "SHIP_SCENARIO_ENEMY_A"
SEED = 1_831_565_813
RANGE_M = 18_000
TRACK_WAIT_TICKS = 4_800
TERMINAL_WAIT_TICKS = 7_200
SAMPLE_TICKS = 15


def strict(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2,
                      allow_nan=False, sort_keys=True) + "\n"


def open_scene(browser: Any, raw: bytes, errors: list[str]):
    page = browser.new_page(viewport={"width": 1000, "height": 760})
    page.set_default_timeout(180_000)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "console",
        lambda message: errors.append("CONSOLE: " + message.text)
        if message.type == "error" and "favicon" not in message.text.lower()
        else None,
    )
    page.add_init_script(f"window.__NAVAL_SIM_SEED__={SEED};")
    page.route(
        "https://aegis.test/**",
        lambda route: route.fulfill(body=raw, content_type="text/html"),
    )
    page.goto("https://aegis.test/sov-d-natural?view3d=0", timeout=90_000)
    page.wait_for_selector("#aegisShipConfirmBtn", timeout=90_000)
    deployment = page.locator("[data-deployment-a]:visible")
    deployment.locator("[data-ally-choice]").select_option("NONE")
    deployment.locator("[data-enemy-choice]").select_option("SOVREMENNY_956")
    deployment.locator("[data-target-choice]").select_option("NONE")
    deployment.locator("[data-enemy-aircraft-choice]").select_option("OFF")
    deployment.locator("[data-enemy-emcon]").select_option("ACTIVE")
    page.locator("#aegisShipSelect").select_option("CG_52_LATE_TICONDEROGA")
    page.locator("#aegisShipConfirmBtn").click()
    page.wait_for_function(
        "window.C55Packaging?.ready&&window.__WIP125_DIAG__&&window.__SOV_D__",
        timeout=120_000,
    )
    page.evaluate(
        """()=>{
          document.getElementById('wip125DepartBtn').click();
          __NAVAL_SIM_DIAG__.ciwsB1Closure.setPaused(true);
          window.requestAnimationFrame=()=>0;
          __NAVAL_SIM_DIAG__.setTerrainDiagBypass(true);
          __NAVAL_SIM_DIAG__.wip13a3SetManualWeather({hsM:0,windSpeedMps:0,precipitation01:0});
        }"""
    )
    return page


def setup_scene(page: Any, range_m: int) -> dict[str, Any]:
    return page.evaluate(
        """({id,rangeM})=>{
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
          own.navigation.heading=own.navigation.previousHeadingWorld=Math.PI/2;
          r.navigation.positionWorld={x:0,y:rangeM*.0038};
          r.navigation.previousPositionWorld={...r.navigation.positionWorld};
          r.navigation.heading=r.navigation.previousHeadingWorld=0;
          d.stepTicks(120);
          const physical=__SHIP_EMITTERS_A__.physical().filter(q=>q.owner===id),
            esm=__ESM_A__.snapshot().contacts;
          const fireControl=q=>/MR-?90|OREKH|FRONT DOME|MR-?123|VYMPEL|BASS TILT/i
            .test(JSON.stringify(q));
          return {ok:true,initial:__SOV_D__.snapshot(id),
            defenseMode:r.weapons.executionD.defenseE?.mode??null,
            idleFireControlPhysicalRows:physical.filter(fireControl),
            idleFireControlEsmContacts:esm.filter(fireControl)};
        }""",
        {"id": SOV_ID, "rangeM": range_m},
    )


def acquire_player_surface_track(
        page: Any, range_m: int) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    audit: list[dict[str, Any]] = []
    for _ in range(0, TRACK_WAIT_TICKS, 60):
        row = page.evaluate(
            """({rangeM,ticks})=>{
              const d=__NAVAL_SIM_DIAG__;d.stepTicks(ticks);
              const tracks=d.observerFacadeC(__AEGIS_ACTIVE_SHIP_RUNTIME__.entityId).tracks;
              const rows=tracks.filter(q=>q.confirmed&&q.classification==='SURFACE'&&q.positionM&&
                Math.hypot(q.positionM.x,q.positionM.y-rangeM)<1500)
                .sort((a,b)=>Math.hypot(a.positionM.x,a.positionM.y-rangeM)-
                  Math.hypot(b.positionM.x,b.positionM.y-rangeM));
              return {target:rows[0]??null,count:tracks.length,
                sources:tracks.map(q=>q.source)};
            }""",
            {"rangeM": range_m, "ticks": 60},
        )
        audit.append(row)
        if row.get("target"):
            return row["target"], audit
    return None, audit


def compact_sample(page: Any, ticks: int) -> dict[str, Any]:
    return page.evaluate(
        """({id,ticks})=>{
          const d=__NAVAL_SIM_DIAG__;d.stepTicks(ticks);
          const r=__AEGIS_ENGAGEMENT_RUNTIME__.ships.get(id),s=__SOV_D__.snapshot(id),
            h=__HARPOON_JOURNAL_F1__.snapshot(),def=d.defenseSnapshotE().ships.find(q=>q.entityId===id);
          const internal=(r.weapons.executionD.sam??[])
            .filter(q=>q?._m22OwnerRuntimeD===r).map(q=>({
            id:q.id,state:q.state,sarhState:q._v1SarhState??null,
            dead:!!q.dead,alive:q.alive!==false,lifeS:Number(q.life??0),
            xWorld:Number(q.x),yWorld:Number(q.y),zM:Number(q.z),
            speedWorldS:Number(q.speed),closestKm:Number(q.closestKm),
            afterClosestTimer:Number(q.afterClosestTimer??0),
            missedTarget:!!q.missedTarget,proxDetonated:!!q.proxDetonated,
            radioCorrectionSequence:Number(q._m22CorrectionSequenceD??0),
            primitiveDiagnostics:Object.fromEntries(Object.entries(q).filter(([key,value])=>
              /reason|phase|termin|impact|ground|sea/i.test(key)&&
              (value==null||['string','number','boolean'].includes(typeof value)))),
            linkMode:q._v1WeaponLinkState?.mode??q._v1WeaponLinkState?.state??null,
            linkRx:Number(q._v1WeaponLinkState?.monitor?.counters?.RX??
              q._v1WeaponLinkState?.monitor?.rxCount??0),
            rfMode:q._sarhRfSeeker?.mode??null,
            rfTrackValid:!!q._sarhRfSeeker?.trackValid,
            rfConfidence:Number(q._sarhRfSeeker?.confidence??0),
            rfRawEchoes:Number(q._sarhRfSeeker?.lastRawEchoCount??0),
            rfClusters:Number(q._sarhRfSeeker?.lastClusterCount??0),
            rfCandidates:Number(q._sarhRfSeeker?.lastCandidateCount??0),
            rfSnr:Number(q._sarhRfSeeker?.lastSnr??0),
            profileId:q._profileId??q.profileId??q._v1ProfileId??null
          }));
          const tracks=[...r.combatSystem.trackManager.tracks.values()].filter(q=>
            q.classification==='ASM'||q.isASM===true).map(q=>({trackId:q.trackId,
              classification:q.classification,confirmed:!!q.confirmed,source:q.sensorSource,
              sensorAgeS:q.sensorAge,zM:q.z}));
          const fireControl=q=>/MR-?90|OREKH|FRONT DOME|MR-?123|VYMPEL|BASS TILT/i
            .test(JSON.stringify(q));
          const fireControlPhysical=__SHIP_EMITTERS_A__.physical()
            .filter(q=>q.owner===id&&fireControl(q));
          const fireControlEsm=__ESM_A__.snapshot().contacts.filter(fireControl);
          return {step:__WIP125_DIAG__.snapshot?.().simStepCounter??null,sov:s,internal,tracks,
            fireControlPhysical,fireControlEsm,
            harpoon:(h.records??[]).map(q=>({missileId:q.missileId,termination:q.termination??null})),
            intercepts:(def?.control?.recentInterceptEvents??[]).map(q=>({trackId:q.trackId,
              step:q.step,weapon:q.weapon,evidence:q.evidence,result:q.result,
              burstMissM:q.burstMissM,relatedKeys:q.relatedKeys??[]})),
            impacts:r.weapons.executionD.impacts??[],core:[...__CORE_SELFTEST_FAILURES__],
            faults:[__WIP125_DIAG__.wip150RuntimeFault(),__WIP125_DIAG__.wip150PresentationFault()]};
        }""",
        {"id": SOV_ID, "ticks": ticks},
    )


def run_scene(browser: Any, raw: bytes, errors: list[str], range_m: int) -> dict[str, Any]:
    page = open_scene(browser, raw, errors)
    setup = setup_scene(page, range_m)
    target, track_audit = acquire_player_surface_track(page, range_m)
    if target:
        release = page.evaluate(
            """trackId=>{
              const d=__NAVAL_SIM_DIAG__,identity=d.a3SetOperatorIdentity(trackId,'HOSTILE'),
                gate=__HARPOON_DIAG_A__.gate(trackId);
              return {identity,gate,fire:gate.ok?__HARPOON_DIAG_A__.fire(trackId):
                {ok:false,reason:'GATE_REJECTED'}};
            }""",
            target["trackId"],
        )
    else:
        release = {"gate": {"ok": False, "reason": "NO_NATURAL_SURFACE_TRACK"},
                   "fire": {"ok": False, "reason": "NO_NATURAL_SURFACE_TRACK"}}

    observations = {
        "mr710Track": False, "autoQueue": False, "mr90Assigned": False,
        "mr90Emitting": False, "launched": False, "midcourseDl": False,
        "sarhSearch": False, "sarhAcquire": False, "sarhTrack": False,
        "sarhPhysicalEcho": False, "sarhAcceptedCandidate": False,
        "maxFireControlPhysicalRows": 0, "physicalFamilies": [],
        "activeDirectorIds": [], "esmFireControlContacts": [],
        "rfPeaks": {"rawEchoes": 0, "clusters": 0, "candidates": 0, "snr": 0},
        "missileEnvelope": {},
    }
    trace: list[dict[str, Any]] = []
    if release["fire"].get("ok"):
        for _ in range(0, TERMINAL_WAIT_TICKS, SAMPLE_TICKS):
            sample = compact_sample(page, SAMPLE_TICKS)
            event_types = {q.get("type") for q in sample["sov"].get("events", [])}
            observations["mr710Track"] |= any(
                q.get("confirmed") and str(q.get("source", "")).startswith("MR710")
                for q in sample["tracks"]
            )
            observations["autoQueue"] |= "M22_AUTO_RELEASE_QUEUED" in event_types
            observations["mr90Assigned"] |= "MR90_TARGET_ASSIGNED" in event_types
            observations["mr90Emitting"] |= any(
                q.get("emissionActive") for q in sample["sov"].get("directors", [])
            )
            observations["launched"] |= sample["sov"]["inventory"]["launched"] > 0
            observations["midcourseDl"] |= any(
                q.get("state") == "DL" or (q.get("linkRx") or 0) > 0
                for q in sample["internal"]
            )
            observations["sarhSearch"] |= any(
                q.get("sarhState") == "SEARCH" for q in sample["internal"]
            )
            observations["sarhAcquire"] |= any(
                q.get("sarhState") in {"ACQUIRE", "REACQUIRE"}
                for q in sample["internal"]
            )
            observations["sarhTrack"] |= any(
                q.get("sarhState") == "TRACK" for q in sample["internal"]
            )
            observations["sarhPhysicalEcho"] |= any(
                (q.get("rfRawEchoes") or 0) > 0 for q in sample["internal"]
            )
            observations["sarhAcceptedCandidate"] |= any(
                (q.get("rfCandidates") or 0) > 0 for q in sample["internal"]
            )
            observations["maxFireControlPhysicalRows"] = max(
                observations["maxFireControlPhysicalRows"],
                len(sample["fireControlPhysical"]),
            )
            for row in sample["fireControlPhysical"]:
                family = str(row.get("family", "UNKNOWN"))
                if family not in observations["physicalFamilies"]:
                    observations["physicalFamilies"].append(family)
            for row in sample["sov"].get("directors", []):
                if row.get("emissionActive") and row.get("id") not in observations["activeDirectorIds"]:
                    observations["activeDirectorIds"].append(row["id"])
            for row in sample["fireControlEsm"]:
                summary = {key: row.get(key) for key in
                           ("contactId", "type", "band", "emitterClass")}
                if summary not in observations["esmFireControlContacts"]:
                    observations["esmFireControlContacts"].append(summary)
            peaks = observations["rfPeaks"]
            for row in sample["internal"]:
                peaks["rawEchoes"] = max(peaks["rawEchoes"], row.get("rfRawEchoes") or 0)
                peaks["clusters"] = max(peaks["clusters"], row.get("rfClusters") or 0)
                peaks["candidates"] = max(peaks["candidates"], row.get("rfCandidates") or 0)
                peaks["snr"] = max(peaks["snr"], row.get("rfSnr") or 0)
                key = str(row["id"])
                envelope = observations["missileEnvelope"].setdefault(key, {
                    "minZM": row["zM"], "maxZM": row["zM"], "last": row,
                })
                envelope["minZM"] = min(envelope["minZM"], row["zM"])
                envelope["maxZM"] = max(envelope["maxZM"], row["zM"])
                envelope["last"] = row
            if (len(trace) == 0 or sample["sov"]["inventory"]["launched"] !=
                    trace[-1]["inventory"]["launched"] or
                    any(q.get("termination") for q in sample["harpoon"])):
                trace.append({
                    "step": sample["step"], "inventory": sample["sov"]["inventory"],
                    "live": sample["sov"]["liveMissiles"], "tracks": sample["tracks"],
                    "harpoon": sample["harpoon"], "intercepts": sample["intercepts"],
                })
            if any(q.get("termination") for q in sample["harpoon"]):
                # One durable sample after the terminal event.
                final = compact_sample(page, SAMPLE_TICKS)
                break
        else:
            final = compact_sample(page, 0)
    else:
        final = compact_sample(page, 0)
    page.close()
    return {"setup": setup, "target": target, "trackAudit": track_audit,
            "release": release, "observations": observations,
            "trace": trace, "final": final}


def signature(scene: dict[str, Any]) -> dict[str, Any]:
    final = scene["final"]
    return {
        "release": scene["release"], "observations": scene["observations"],
        "inventory": final["sov"]["inventory"],
        "events": final["sov"]["events"], "harpoon": final["harpoon"],
        "intercepts": final["intercepts"], "impacts": final["impacts"],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("html", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--single", action="store_true",
                        help="skip the exact-repeat scene while iterating")
    parser.add_argument("--range-m", type=int, default=RANGE_M,
                        help="initial ship separation; default is the natural 18 km gate")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    raw = args.html.read_bytes()
    errors: list[str] = []
    with sync_playwright() as playwright:
        browser = launch(playwright, False)
        scene = run_scene(browser, raw, errors, args.range_m)
        repeat = None if args.single else run_scene(browser, raw, errors, args.range_m)
        browser.close()

    obs = scene["observations"]
    final = scene["final"]
    termination = next((q.get("termination") for q in final["harpoon"]
                        if q.get("termination")), None)
    launched_ids = {
        q.get("missileId") for q in final["sov"]["events"]
        if q.get("type") == "M22_9M38_LAUNCHED"
    }
    related = " ".join(
        str(key) for event in final["intercepts"]
        for key in event.get("relatedKeys", [])
    )
    idle_physical = scene["setup"].get("idleFireControlPhysicalRows", [])
    idle_esm = scene["setup"].get("idleFireControlEsmContacts", [])
    physical_families = " ".join(obs["physicalFamilies"]).upper()
    esm_fire_control = strict(obs["esmFireControlContacts"]).upper()
    checks = {
        "pageErrors": not errors,
        "runtime": bool(scene["setup"].get("ok")),
        "defenderAuto": scene["setup"].get("defenseMode") == "AUTO",
        "naturalPlayerSurfaceTrack": bool(scene.get("target")),
        "nativeHarpoonRelease": bool(scene["release"].get("gate", {}).get("ok") and
                                      scene["release"].get("fire", {}).get("ok")),
        "noSyntheticPlayerTrackSource": not any(
            str(source).upper().startswith("TEST")
            for row in scene["trackAudit"] for source in row.get("sources", [])
        ),
        "naturalMr710AsmTrack": obs["mr710Track"],
        "autoQueue": obs["autoQueue"],
        "mr90Assigned": obs["mr90Assigned"],
        "mr90PhysicalEmission": obs["mr90Emitting"],
        "idleMr90Mr123PhysicalRowsZero": not idle_physical,
        "idleMr90Mr123EsmContactsZero": not idle_esm,
        "assignedMr90OnlyPhysicalRow": (
            obs["maxFireControlPhysicalRows"] == 1
            and len(obs["activeDirectorIds"]) == 1
            and ("3R90" in physical_families or "OP-3" in physical_families)
            and "MR-123" not in physical_families
        ),
        "assignedMr90SingleEsmContact": (
            len(obs["esmFireControlContacts"]) == 1
            and ("3R90" in esm_fire_control or "OP-3" in esm_fire_control)
            and "MR-123" not in esm_fire_control
        ),
        "real9M38Release": obs["launched"] and bool(launched_ids),
        "radioCorrectionMidcourse": obs["midcourseDl"],
        "sarhSearch": obs["sarhSearch"],
        "sarhPhysicalEcho": obs["sarhPhysicalEcho"],
        "sarhAcceptedCandidate": obs["sarhAcceptedCandidate"],
        "sarhTrack": obs["sarhTrack"],
        "terminalOutcome": termination is not None,
        "m22TerminalEvidence": any(str(mid) in related for mid in launched_ids),
        "noSovImpact": not final["impacts"],
        "snapshotNoTruth": final["sov"].get("truthFieldsExposed") is False,
        "faultFree": not final["core"] and all(q is None for q in final["faults"]),
        "fixedSeedRepeatExact": repeat is None or strict(signature(scene)) == strict(signature(repeat)),
    }
    report = {
        "schema": "AEGIS_SOV_D_NATURAL_M22_DEFENCE_GATE_1",
        "pass": all(checks.values()),
        "candidate": {"file": args.html.name, "bytes": len(raw),
                      "sha256": hashlib.sha256(raw).hexdigest()},
        "seed": SEED,
        "scenario": {"player": "CG_52_LATE_TICONDEROGA",
                     "defender": "SOVREMENNY_956", "weapon": "RGM-84D_HARPOON",
                     "rangeM": args.range_m, "fixedTickHz": 60,
                     "authority": "NATIVE_SPQ_TRACK__NATIVE_HARPOON__NATIVE_MR710_TRACK__AUTO_M22__MR90_SARH",
                     "trackOrMeasurementInjectionUsed": False},
        "checks": checks, "scene": scene, "repeatSignature": None if repeat is None else signature(repeat),
        "errors": errors,
    }
    (args.out / "natural-m22-combat.json").write_text(strict(report), encoding="utf-8")
    print(json.dumps({"pass": report["pass"], "checks": len(checks),
                      "failed": [key for key, value in checks.items() if not value],
                      "errors": errors}, ensure_ascii=False), flush=True)
    raise SystemExit(0 if report["pass"] else 1)


if __name__ == "__main__":
    main()
