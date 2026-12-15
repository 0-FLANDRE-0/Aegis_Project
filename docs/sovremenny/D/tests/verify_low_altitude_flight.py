#!/usr/bin/env python3
"""Deterministic 9M38 low-altitude flight-path regression.

This is a focused command/physics gate, not an RF performance test.  It
instruments the packed product only in the served browser copy and runs the
real ``updateMissile`` fixed-tick path with a continuously observed target.
The fixture never replaces the missile integrator, guidance law, 6DOF model,
fuze or sea-impact branch.

The low-altitude matrix is 12/25/30 km x stationary/250 m/s closing at 200 m.
The same matrix at 5 km is retained as a high-altitude control.  A second run
must be bit-identical.  The test also proves that the pre-existing ESSM sea
clearance function and common launch configuration helper are byte-identical
to the SOV_C baseline.
"""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "docs" / "bunkerhill" / "K"))
from browser_i import launch  # noqa: E402


DEFAULT_BASELINE = ROOT / "Aegis_SIM_v48_WIP_SOV_C.html"
DEFAULT_CANDIDATE = ROOT / "Aegis_SIM_v48_WIP_SOV_D.html"
PACKED = re.compile(rb'(data-c55-index="13">)([^<]+)')
SEED = 1_831_565_813


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def unpack(raw: bytes) -> bytes:
    rows = list(PACKED.finditer(raw))
    if len(rows) != 1:
        raise AssertionError(f"packed-main-count:{len(rows)}")
    return gzip.decompress(base64.b64decode(rows[0].group(2), validate=True))


def function_rows(source: str, name: str) -> list[str]:
    """Extract ordinary function declarations, including duplicate owners."""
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


PROBE_JS = r"""()=>{
  const DT=SIM_FIXED_DT,finite=v=>Number.isFinite(v)?v:null;

  function forceObservation(m,em,terminal){
    m._wip75DeterministicRf=terminal;
    m.sarhAlive=terminal;m._illuminatorGuided=terminal;
    m._illuminatorId=terminal?0:null;
    const st=m._sarhRfSeeker??(m._sarhRfSeeker={});
    const P=new Float64Array(36);for(let i=0;i<6;i++)P[i*6+i]=i<3?1:.01;
    st.mode=terminal?'TRACK':'SEARCH';st.trackValid=terminal;
    st.lastHitAgeS=terminal?0:999;st.confidence=terminal?1:0;
    st.trackStableAgeS=terminal?10:0;st.missAgeS=0;st.lastSnr=terminal?100:0;
    st._kfX=new Float64Array([worldToMeters(em.x),worldToMeters(em.y),em.z,
      worldSpeedToMps(em.vx??0),worldSpeedToMps(em.vy??0),em.vz??0]);
    st._kfP=P;
    // updateMissile increments life before the receiver step.  Stamp the next
    // fixed tick so the real guidance/control/physics path consumes this
    // deterministic observation without replacing that path.
    m._v1SarhSensorUpdatedLife=m.life+DT;
  }

  function makeM22(setup,caseIndex){
    const em=setup.em,trackId=setup.trackId;
    const ox=aircraft.x(),oy=aircraft.y(),oz=14.01931;
    const dx=worldToMeters(em.x-ox),dy=worldToMeters(em.y-oy),dz=em.z-oz;
    const rawEl=Math.atan2(dz,Math.max(1,Math.hypot(dx,dy)));
    const launchEl=clamp(rawEl,deg(5),deg(82)),az=Math.atan2(dy,dx),rail=30;
    const dir={x:Math.cos(launchEl)*Math.cos(az),
      y:Math.cos(launchEl)*Math.sin(az),z:Math.sin(launchEl)};
    const vx=dir.x*rail,vy=dir.y*rail,vz=dir.z*rail;
    const m={
      id:990000+caseIndex,spawnTime:0,ownerEntityId:'DIAG_SOV',
      ownerProfileId:'SOVREMENNY_956',assignedTargetId:trackId,
      x:ox,y:oy,z:oz,vx:mpsToWorldSpeed(vx),vy:mpsToWorldSpeed(vy),vz,
      speed:mpsToWorldSpeed(Math.hypot(vx,vy,vz)),heading:az,pitch:launchEl,
      velAngle:az,velPitch:launchEl,vlsPhase:false,pitchoverPhase:false,
      state:'IOG',dlAlive:true,sarhAlive:false,seekerType:'SARH',
      seekerLocked:false,seekerLockType:null,seekerLockId:null,seekerAngle:az,
      lastCmdX:em.x,lastCmdY:em.y,lastCmdZ:em.z,lastCmdVx:em.vx,
      lastCmdVy:em.vy,lastCmdVz:em.vz??0,iogAge:0,closestKm:999,
      afterClosestTimer:0,proxArmRangeKm:sovDM22FuzeProfileD().armingRangeKm,
      proxArmed:false,proxMissDistKm:999,proxDetonated:false,
      missedTarget:false,life:0,maxLife:SOV_D_9M38_SPEC.maxLifeS,
      dead:false,alive:true,weaponType:'M22_9M38',_renderKindD:'M22',
      _renderWeaponTypeD:'M22_9M38',_visualProfileId:SOV_D_9M38_SPEC.profileId,
      _interceptWarheadKeyD:'M22_9M38',
      _launchPointD:{xM:worldToMeters(ox),yM:worldToMeters(oy),zM:oz},
      _launchDirectionD:{...dir},_m22TravelM_D:0,
      _v1AllowLaunchGuidanceOverlap:false
    };
    m._weaponLinkProviderD={
      schema:'DIAGNOSTIC_IDEAL_M22_RADIO_CORRECTION',
      uplinkAvailable:()=>m.life+1e-9>=SOV_D_9M38_SPEC.radioCorrectionBeginS,
      downlinkAvailable:()=>false,track:()=>tracks.get(trackId),truthUsed:false
    };
    initializeMissileV1(m,SOV_D_9M38_SPEC.profileId);
    tagWorldEntityOwnershipV48Wip11A(m,'FRIENDLY_ORDNANCE','DIAG_SOV');
    missiles.push(m);
    return {m,launch:{rawElevationDeg:rawEl*180/Math.PI,
      railElevationDeg:launchEl*180/Math.PI}};
  }

  function runOne(cfg,idx){
    _wip75ResetCase((1831565813+idx)>>>0);
    const dz=cfg.altM-14.01931;
    const horizontalKm=Math.sqrt(Math.max(1,(cfg.slantRangeKm*1000)**2-dz*dz))/1000;
    const setup=_wip75CreateTarget({rangeKm:horizontalKm,bearingDeg:0,
      speedMps:cfg.closingMps,altM:cfg.altM,vzMps:0});
    delete setup.em.label;setup.em.acType='DIAGNOSTIC_AIR_TARGET';
    setup.em.rcsM2=5;
    const made=makeM22(setup,idx),m=made.m,em=setup.em;
    let closestM=Infinity,closestAtS=0,passedAgeS=0,passedAtS=null,
      minAltitudeM=m.z,apogeeM=m.z,maxSpeedMps=30,
      seaGuardTicks=0,terminalCaptureAtS=null,radioCorrectionAtS=null;
    const samples=[];
    const maxTicks=Math.ceil(120/DT);
    for(let tick=0;tick<maxTicks&&!m.dead&&em.alive;tick++){
      _wip75SyncTrack(em);
      const beforeRangeM=Math.hypot(worldToMeters(em.x-m.x),
        worldToMeters(em.y-m.y),(em.z??0)-(m.z??0));
      const terminal=beforeRangeM<=m._v1Profile.terminalRangeKm*1000;
      if(terminal&&terminalCaptureAtS==null)terminalCaptureAtS=m.life;
      forceObservation(m,em,terminal);
      updateMissile(m,DT);
      em.x+=(em.vx??0)*DT;em.y+=(em.vy??0)*DT;em.z+=(em.vz??0)*DT;
      em.life=(em.life??0)+DT;_wip75SyncTrack(em);simStepCounter++;
      const rangeM=Math.hypot(worldToMeters(em.x-m.x),
        worldToMeters(em.y-m.y),(em.z??0)-(m.z??0));
      if(rangeM<closestM){closestM=rangeM;closestAtS=m.life;passedAgeS=0;}
      else if(rangeM>closestM+2){passedAgeS+=DT;if(passedAgeS>=.5&&passedAtS==null)passedAtS=m.life;}
      const speed=Math.hypot(worldSpeedToMps(m.vx??0),
        worldSpeedToMps(m.vy??0),m.vz??0);
      minAltitudeM=Math.min(minAltitudeM,m.z??0);apogeeM=Math.max(apogeeM,m.z??0);
      maxSpeedMps=Math.max(maxSpeedMps,speed);
      if(m._v1SeaClearanceGuard||m._sovDM22SeaClearanceGuardD)seaGuardTicks++;
      if((m._weaponLinkB3?.uplink?.rxSeq??0)>0&&radioCorrectionAtS==null)
        radioCorrectionAtS=m.life;
      if(tick%6===0)samples.push({timeS:m.life,altitudeM:m.z,
        rangeM,speedMps:speed,velocityPitchDeg:(m.velPitch??0)*180/Math.PI,
        guidance:m._v1GuidancePhase??null,source:m._v1TargetState?.source??null,
        seaGuard:!!(m._v1SeaClearanceGuard||m._sovDM22SeaClearanceGuardD)});
      if(passedAtS!=null&&passedAgeS>=1&&!m.proxDetonated)break;
    }
    const deathReason=String(m._deathReason??m._gameTermReason??
      (!em.alive?'TARGET_DESTROYED':passedAtS!=null?'PASSED_TARGET':'TIMEOUT'));
    return {caseId:`R${cfg.slantRangeKm}_A${cfg.altM}_V${cfg.closingMps}`,
      input:{...cfg,horizontalRangeKm:horizontalKm},launch:made.launch,deathReason,
      seaImpact:deathReason==='SEA_IMPACT',seaImpactBeforePass:deathReason==='SEA_IMPACT'&&passedAtS==null,
      proxDetonated:!!m.proxDetonated,missileDead:!!m.dead,targetAlive:!!em.alive,
      passedTarget:passedAtS!=null,passedAtS,flightTimeS:m.life,
      closestM,closestAtS,minAltitudeM,apogeeM,maxSpeedMps,
      seaGuardTicks,terminalCaptureAtS,radioCorrectionAtS,
      final:{altitudeM:finite(m.z),speedMps:finite(Math.hypot(
        worldSpeedToMps(m.vx??0),worldSpeedToMps(m.vy??0),m.vz??0))},samples};
  }

  const rows=[];let idx=1;
  for(const altM of [200,5000])for(const slantRangeKm of [12,25,30])
    for(const closingMps of [0,250])rows.push(runOne({altM,slantRangeKm,closingMps},idx++));
  return {schema:'SOV_D_M22_LOW_ALTITUDE_FLIGHT_GATE_1',fixedDt:DT,
    fixture:{actualUpdateMissile:true,realSixDof:true,controlOverride:false,
      radioCorrection:'observed track after profile delay',
      terminalSarh:'deterministic TRACK inside profile terminal range',
      rfFrontendBypassed:true,truthUse:'fixture creation and post-hoc CPA only'},rows};
}"""


def instrument(raw: bytes) -> bytes:
    rows = list(PACKED.finditer(raw))
    if len(rows) != 1:
        raise AssertionError(f"packed-main-count:{len(rows)}")
    row = rows[0]
    source = gzip.decompress(base64.b64decode(row.group(2), validate=True)).decode("utf-8")
    anchor = "function sovHullA(x){"
    if source.count(anchor) != 1:
        raise AssertionError(f"instrument-anchor-count:{source.count(anchor)}")
    source = source.replace(
        anchor,
        "window.__SOV_D_LOW_ALT_GATE__=Object.freeze({run:" + PROBE_JS + "});\n" + anchor,
        1,
    )
    encoded = base64.b64encode(gzip.compress(source.encode(), compresslevel=9, mtime=0))
    return raw[: row.start(2)] + encoded + raw[row.end(2) :]


def run_browser(raw: bytes) -> tuple[dict[str, Any], list[str]]:
    served = instrument(raw)
    errors: list[str] = []
    with sync_playwright() as playwright:
        browser = launch(playwright, False)
        page = browser.new_page(viewport={"width": 1000, "height": 760})
        page.set_default_timeout(300_000)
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
            lambda route: route.fulfill(body=served, content_type="text/html"),
        )
        page.goto("https://aegis.test/sov-d-low-alt?view3d=0", wait_until="load", timeout=90_000)
        page.wait_for_selector("#aegisShipConfirmBtn", timeout=90_000)
        deployment = page.locator("[data-deployment-a]:visible")
        deployment.locator("[data-ally-choice]").select_option("NONE")
        deployment.locator("[data-enemy-choice]").select_option("SOVREMENNY_956")
        deployment.locator("[data-target-choice]").select_option("NONE")
        deployment.locator("[data-enemy-aircraft-choice]").select_option("OFF")
        page.locator("#aegisShipSelect").select_option("CG_52_LATE_TICONDEROGA")
        page.locator("#aegisShipConfirmBtn").click()
        page.wait_for_function(
            "window.C55Packaging?.ready&&window.__SOV_D_LOW_ALT_GATE__", timeout=120_000
        )
        first = page.evaluate("()=>window.__SOV_D_LOW_ALT_GATE__.run()")
        second = page.evaluate("()=>window.__SOV_D_LOW_ALT_GATE__.run()")
        browser.close()
    return {"first": first, "second": second, "servedBytes": len(served)}, errors


def emit(report: dict[str, Any], output: Path | None) -> None:
    encoded = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(encoded, encoding="utf-8")
    print(
        json.dumps(
            {"status": report["status"], "pass": report["pass"], "failed": report["failed"]},
            ensure_ascii=False,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    parser.add_argument("--candidate", type=Path, default=DEFAULT_CANDIDATE)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    missing = [str(path) for path in (args.baseline, args.candidate) if not path.is_file()]
    if missing:
        report = {"schema": "SOV_D_M22_LOW_ALTITUDE_FLIGHT_REPORT_1", "status": "NOT_RUN", "pass": False, "failed": ["INPUT_MISSING"], "missing": missing}
        emit(report, args.output)
        raise SystemExit(2)

    base_raw, candidate_raw = args.baseline.read_bytes(), args.candidate.read_bytes()
    base_js, candidate_js = unpack(base_raw).decode(), unpack(candidate_raw).decode()
    protected_names = ["_samSeaClearanceRateGuard", "_samVlsControlConfig", "computeTruePN3D"]
    protected: dict[str, Any] = {}
    for name in protected_names:
        before = [digest(row.encode()) for row in function_rows(base_js, name)]
        after = [digest(row.encode()) for row in function_rows(candidate_js, name)]
        protected[name] = {"baseline": before, "candidate": after, "exact": bool(before) and before == after}

    essm_call = """if(m.guidanceCore==='v1' && m.isESSM){
  const sg=_samSeaClearanceRateGuard(m,true,m._rangeKmCached,dt);
  if(sg){
    m._v1SeaProjectedAltM=sg.projectedAltM;m._v1SeaMarginM=sg.marginM;
    if(sg.active){omegaPitCmd=Math.max(omegaPitCmd,sg.omegaFloor);m._v1SeaClearanceGuard=true;m._v1SeaRequiredPitch=sg.requiredPitch;}
  }
}"""
    helper_call = "const sg=sovDM22SeaClearanceRateGuardD(m,m._rangeKmCached,dt);"
    helper_branch = "else if(m.guidanceCore==='v1' && sovDIsM22MissileD(m)){"

    browser, errors = run_browser(candidate_raw)
    first, second = browser["first"], browser["second"]
    low_rows = [row for row in first["rows"] if row["input"]["altM"] == 200]
    high_rows = [row for row in first["rows"] if row["input"]["altM"] == 5000]
    checks = {
        "actualCommonFlightPath": bool(first["fixture"]["actualUpdateMissile"] and first["fixture"]["realSixDof"] and not first["fixture"]["controlOverride"]),
        "fixed60Hz": abs(first["fixedDt"] - 1 / 60) < 1e-12,
        "matrixComplete": len(first["rows"]) == 12 and len(low_rows) == 6 and len(high_rows) == 6,
        "deterministicRepeatExact": first == second,
        "lowAltitudeNoSeaImpactBeforePass": all(not row["seaImpactBeforePass"] for row in low_rows),
        "lowAltitudeNoSeaImpact": all(not row["seaImpact"] for row in low_rows),
        "lowAltitudeOutcomeRecorded": all(row["missileDead"] or not row["targetAlive"] or row["passedTarget"] for row in low_rows),
        "lowAltitudeGuardActuallyConsumed": all(row["seaGuardTicks"] > 0 for row in low_rows),
        "highAltitudeControlNoSeaImpact": all(not row["seaImpact"] for row in high_rows),
        "highAltitudeControlOutcomeRecorded": all(row["missileDead"] or not row["targetAlive"] or row["passedTarget"] for row in high_rows),
        "essmAndCommonHelpersByteExact": all(row["exact"] for row in protected.values()),
        "essmControlCallExact": base_js.count(essm_call) == 2 and candidate_js.count(essm_call) == 2,
        "m22HelperDefinedOnceAndCalledTwice": len(function_rows(candidate_js, "sovDM22SeaClearanceRateGuardD")) == 1 and candidate_js.count(helper_call) == 2 and candidate_js.count(helper_branch) == 2,
        "pageAndConsoleErrorsZero": not errors,
    }
    failed = [name for name, value in checks.items() if not value]
    report = {
        "schema": "SOV_D_M22_LOW_ALTITUDE_FLIGHT_REPORT_1",
        "status": "PASS" if not failed else "FAIL",
        "pass": not failed,
        "failed": failed,
        "checks": checks,
        "protectedFunctions": protected,
        "product": {"path": str(args.candidate), "bytes": len(candidate_raw), "sha256": digest(candidate_raw), "javascriptSha256": digest(unpack(candidate_raw))},
        "baseline": {"path": str(args.baseline), "bytes": len(base_raw), "sha256": digest(base_raw), "javascriptSha256": digest(unpack(base_raw))},
        "instrumentation": {"servedOnly": True, "servedBytes": browser["servedBytes"], "productModified": False},
        "errors": errors,
        "rows": first["rows"],
    }
    emit(report, args.output)
    raise SystemExit(0 if not failed else 1)


if __name__ == "__main__":
    main()
