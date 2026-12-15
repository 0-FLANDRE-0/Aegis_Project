#!/usr/bin/env python3
"""Execute the product's 9M38 guidance-isolation contracts in a browser.

This is deliberately a narrow, deterministic test.  It calls the exact live
guidance, autopilot and game-termination functions from the generated product;
it does not use the detached ENV capsule and does not create a synthetic truth
target in the game world.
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
sys.path.insert(0, str(ROOT / "docs/bunkerhill/K"))
from browser_i import launch  # noqa: E402


SEED = 1_831_565_813
PACKED = re.compile(rb'(data-c55-index="13">)([^<]+)')


def strict(value: object) -> str:
    return json.dumps(
        value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False
    ) + "\n"


PROBE_JS = r"""()=>{
  const profile=sovDM22MissileProfileD(), dt=1/60;
  const makeMissile=(id=910001)=>{
    const m={id,x:0,y:0,z:1200,vx:mpsToWorldSpeed(620),vy:0,vz:15,
      speed:mpsToWorldSpeed(Math.hypot(620,15)),life:8,guidanceCore:'v1',
      _v1Profile:profile,navProfileId:profile.navProfileId,isESSM:false,
      heading:0,velAngle:0,velPitch:Math.atan2(15,620),pitch:0,
      samSixDofEnabled:true,_sam6dofAuthorityReady:true,availableG:7.25,
      _navStreamSaltB2:0};
    samNavB1Init(m,true);
    return m;
  };
  const target={isValid:true,source:'SARH_RF_EKF',confidence:.92,
    rangeM:5500,rangeKm:5.5,posM:{x:5400,y:820,z:1550},
    velMps:{x:-210,y:45,z:-8},accMps2:{x:125,y:-91,z:67},
    canAcquireAuthority:true,canHoldAuthority:true};

  // The only changed inputs are obsolete APN/ZEM/truth-CPA state.  PN_ONLY
  // output must therefore remain bit-identical.
  const clean=makeMissile(),poison=makeMissile();
  Object.assign(poison,{apnAx:9e8,apnAy:-8e8,apnAz:7e8,
    apnLastVxMps:-6e8,apnLastVyMps:5e8,apnLastVzMps:-4e8,
    _predictedCPAm:3e8,_predictedCPATime:-2e8,
    _zemXm:1e8,_zemYm:-1e8,_zemZm:5e7,
    _v1AccelEst:{x:6e8,y:-7e8,z:8e8,lastVx:9e8,lastVy:-9e8,
      lastVz:4e8,lastSource:'DL_TRACK',sourceResetCount:77}});
  const cleanCommand=computeGuidanceAccelV1(clean,target,dt,'ENDGAME');
  const poisonCommand=computeGuidanceAccelV1(poison,target,dt,'ENDGAME');
  const commandKeys=['ax','ay','az','phase','N','predictedCPA','predictedCPATime'];
  const commandView=q=>Object.fromEntries(commandKeys.map(k=>[k,q[k]]));
  const cleanView=commandView(cleanCommand),poisonView=commandView(poisonCommand);

  // Exercise the actual legacy-rate bridge.  At 80 km the retained Standard
  // Missile WIP77 policy must rate-limit, while 9M38 must pass through.
  const m22Rate={_v1Profile:profile,isESSM:false,guidanceCore:'NONE',
    _rangeKmCached:80,_v1TerminalActive:false,_wip79KappaActive:false};
  const smRate={_v1Profile:{id:'SM2MR_BLKIIIA_SIM'},isESSM:false,
    guidanceCore:'NONE',_rangeKmCached:80,_v1TerminalActive:false,
    _wip79KappaActive:false};
  const rawYaw=deg(15),rawPitch=deg(-11);
  const m22RateOut=applyGuidanceKernelV1ToLegacyRates(
    m22Rate,rawYaw,rawPitch,dt);
  const smRateOut=applyGuidanceKernelV1ToLegacyRates(
    smRate,rawYaw,rawPitch,dt);

  // Exercise the actual autopilot bridge with a ready BODY-6DOF authority
  // sample.  Its available-G value must be the authoritative M22 cap.
  const authority=makeMissile(910002);
  const authorityOut=applyAccelCommandToAutopilotV1(
    authority,{ax:0,ay:250,az:180},dt);

  // Exercise the exact observation-only evaluator used by the live tick.
  // Track once, then search past the observed crossing with no fuze event.
  const termMissile={};
  const observed=(nowS,mode,tracked)=>({
    profileId:profile.id,kind:'SARH',sensorActive:true,nowS,mode,
    trackValid:tracked,hitAgeS:tracked?.04:10,confidence:tracked?.9:0,
    trackPosM:tracked?{x:8000,y:0,z:1000}:null,
    trackVelMps:tracked?{x:0,y:0,z:0}:null,
    ownPosM:{x:0,y:0,z:1000},ownVelMps:{x:1000,y:0,z:0},
    alternateGuidance:false,fuzeDetonated:false
  });
  const termAtTrack=gameFlightTerminationEvaluateV48(
    termMissile,observed(0,'TRACK',true));
  const termBefore=gameFlightTerminationEvaluateV48(
    termMissile,observed(10,'SEARCH',false));
  const termAfter=gameFlightTerminationEvaluateV48(
    termMissile,observed(11,'SEARCH',false));

  const checks={
    profilePnOnly:profile.guidanceLaw==='PN_ONLY',
    apnHelperDisabled:["TRANSITION","TERMINAL","ENDGAME"].every(
      p=>sovDGuidanceAllowsApnD(profile,p)===false),
    zemHelperDisabled:["TERMINAL","ENDGAME"].every(
      p=>sovDGuidanceAllowsZemD(profile,p)===false),
    truthCpaSteeringDenied:sovDLegacyTruthCpaSteeringAllowedD(clean)===false,
    legacyAccelerationDenied:sovDLegacyAccelerationPredictionAllowedD(clean)===false,
    standardHeuristicsDenied:sovDStandardMissileHeuristicsAllowedD(clean)===false,
    pnCommandPoisonInvariant:JSON.stringify(cleanView)===JSON.stringify(poisonView),
    pnCommandFinite:Object.values(cleanView).filter(v=>typeof v==='number')
      .every(Number.isFinite),
    apnEstimatorNotConsumed:poison._v1AccelEst.sourceResetCount===77&&
      poison._v1AccelEst.lastSource==='DL_TRACK',
    truthCpaFieldsNotConsumed:poison._predictedCPAm===3e8&&
      poison._zemXm===1e8&&poison._zemYm===-1e8&&poison._zemZm===5e7,
    wip77BypassedForM22:m22Rate._energyRateLimited===false&&
      m22RateOut.omegaYawCmd===rawYaw&&m22RateOut.omegaPitCmd===rawPitch,
    wip77ControlDiscriminates:smRate._energyRateLimited===true&&
      Math.hypot(smRateOut.omegaYawCmd,smRateOut.omegaPitCmd)<
        Math.hypot(rawYaw,rawPitch),
    dedicatedSixDofAuthority:authority.samSixDofEnabled===true&&
      authority._sam6dofAuthorityReady===true&&
      authority._v1AutopilotMaxG===authority.availableG&&
      authorityOut?.gAchieved<=authority.availableG+1e-12,
    observationTerminationExecutes:termAtTrack===null&&termBefore===null&&
      termAfter==='TERMINAL_MISS_POST_CROSS'&&
      termMissile._gameFlightTerm?.everTracked===true,
    terminationMemoObservationOnly:termMissile._gameFlightTerm?.predictedCrossS===8&&
      termMissile._gameFlightTerm?.lastTrackKind==='SARH'
  };
  return {checks,pass:Object.values(checks).every(Boolean),profile:{id:profile.id,
    guidanceLaw:profile.guidanceLaw,terminalAuthority:profile.terminalAuthority,
    sixDofProfileId:profile.sixDofProfileId},commands:{clean:cleanView,
    poisoned:poisonView},legacyRateBridge:{raw:{yaw:rawYaw,pitch:rawPitch},
    m22:{...m22RateOut,limited:m22Rate._energyRateLimited},
    sm2Control:{...smRateOut,limited:smRate._energyRateLimited}},
    sixDofAuthority:{availableG:authority.availableG,
      autopilotMaxG:authority._v1AutopilotMaxG,out:authorityOut},
    termination:{atTrack:termAtTrack,before:termBefore,after:termAfter,
      memo:{everTracked:termMissile._gameFlightTerm?.everTracked??false,
        predictedCrossS:termMissile._gameFlightTerm?.predictedCrossS??null,
        lastGoodS:termMissile._gameFlightTerm?.lastGoodS??null,
        lastRangeM:termMissile._gameFlightTerm?.lastRangeM??null,
        lastClosingMps:termMissile._gameFlightTerm?.lastClosingMps??null,
        lastTrackKind:termMissile._gameFlightTerm?.lastTrackKind??null}},
    core:[...__CORE_SELFTEST_FAILURES__]};
}"""


def instrument(raw: bytes) -> bytes:
    """Expose one test-only closure from inside the packed product module."""
    rows = list(PACKED.finditer(raw))
    if len(rows) != 1:
        raise AssertionError(f"packed-main-count:{len(rows)}")
    row = rows[0]
    source = gzip.decompress(
        base64.b64decode(row.group(2), validate=True)
    ).decode("utf-8")
    anchor = "function sovHullA(x){"
    if source.count(anchor) != 1:
        raise AssertionError(f"guidance-test-anchor:{source.count(anchor)}")
    bridge = (
        "window.__SOV_D_GUIDANCE_TEST__=Object.freeze({probe:"
        + PROBE_JS
        + "});\n"
    )
    source = source.replace(anchor, bridge + anchor, 1)
    encoded = base64.b64encode(
        gzip.compress(source.encode("utf-8"), compresslevel=9, mtime=0)
    )
    return raw[:row.start(2)] + encoded + raw[row.end(2):]


def run(html: Path) -> dict[str, Any]:
    original = html.read_bytes()
    raw = instrument(original)
    errors: list[str] = []
    with sync_playwright() as playwright:
        browser = launch(playwright, False)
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
        page.goto("https://aegis.test/sov-d-guidance-isolation?view3d=0",
                  wait_until="load", timeout=90_000)
        page.wait_for_selector("#aegisShipConfirmBtn", timeout=90_000)
        deployment = page.locator("[data-deployment-a]:visible")
        deployment.locator("[data-ally-choice]").select_option("NONE")
        deployment.locator("[data-enemy-choice]").select_option(
            "SOVREMENNY_956"
        )
        deployment.locator("[data-target-choice]").select_option("NONE")
        deployment.locator("[data-enemy-aircraft-choice]").select_option("OFF")
        page.locator("#aegisShipSelect").select_option(
            "CG_52_LATE_TICONDEROGA"
        )
        page.locator("#aegisShipConfirmBtn").click()
        page.wait_for_function("window.C55Packaging?.ready&&window.__SOV_D__",
                               timeout=120_000)
        result = page.evaluate("()=>window.__SOV_D_GUIDANCE_TEST__.probe()")
        page.close()
        browser.close()
    result["checks"]["pageErrorsZero"] = not errors
    result["checks"]["coreSelfTestsZero"] = not result.get("core")
    result["pass"] = all(result["checks"].values())
    result["candidate"] = {
        "file": html.name,
        "bytes": len(original),
        "sha256": hashlib.sha256(original).hexdigest(),
    }
    result["testInstrumentation"] = {
        "productFileModified": False,
        "servedPackedModuleInstrumented": True,
        "instrumentedBytes": len(raw),
        "purpose": "Expose exact live lexical functions read-only to this test",
    }
    result["seed"] = SEED
    result["errors"] = errors
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("html", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    report = run(args.html)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(strict(report), encoding="utf-8")
    failed = [key for key, value in report["checks"].items() if not value]
    print(json.dumps({"pass": report["pass"], "checks": len(report["checks"]),
                      "failed": failed, "errors": report["errors"]},
                     ensure_ascii=False), flush=True)
    raise SystemExit(0 if report["pass"] else 1)


if __name__ == "__main__":
    main()
