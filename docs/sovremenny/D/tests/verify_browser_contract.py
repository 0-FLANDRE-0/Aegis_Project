#!/usr/bin/env python3
"""Browser lifecycle contract for the final SOV_D product.

The test deliberately does not create tracks, measurements, targets, or
weapon releases.  It covers only deployment/lifecycle, mass, physical emitter
publication, save migration, and deterministic fresh-scene state.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "docs/bunkerhill/K"))
from browser_i import launch  # noqa: E402


SEED = 1_831_565_813
SOV_ID = "SHIP_SCENARIO_ENEMY_A"
ALLY_ID = "SHIP_SCENARIO_ALLY_F"
SOV_PROFILE = "SOVREMENNY_956"
EXPECTED_MASS_KG = 7_940_000


def strict(value: object) -> str:
    return json.dumps(
        value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False
    ) + "\n"


def open_scene(browser: Any, raw: bytes, errors: list[dict[str, str]], label: str):
    page = browser.new_page(viewport={"width": 1000, "height": 760})
    page.set_default_timeout(180_000)
    page.on(
        "pageerror",
        lambda error: errors.append(
            {"scene": label, "kind": "pageerror", "message": str(error)}
        ),
    )
    page.on(
        "console",
        lambda message: errors.append(
            {"scene": label, "kind": "console.error", "message": message.text}
        )
        if message.type == "error" and "favicon" not in message.text.lower()
        else None,
    )
    page.add_init_script(f"window.__NAVAL_SIM_SEED__={SEED};")
    page.route(
        "https://aegis.test/**",
        lambda route: route.fulfill(body=raw, content_type="text/html"),
    )
    page.goto(f"https://aegis.test/sov-d-browser-contract-{label}?view3d=0",
              wait_until="load", timeout=90_000)
    page.wait_for_selector("#aegisShipConfirmBtn", timeout=90_000)
    deployment = page.locator("[data-deployment-a]:visible")
    deployment.locator("[data-ally-choice]").select_option(
        "DDG_119_LATE_FLIGHT_IIA"
    )
    deployment.locator("[data-enemy-choice]").select_option(SOV_PROFILE)
    deployment.locator("[data-target-choice]").select_option("NONE")
    deployment.locator("[data-enemy-aircraft-choice]").select_option("OFF")
    if deployment.locator("[data-enemy-emcon]").count():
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
          __NAVAL_SIM_DIAG__.stepTicks(12);
        }"""
    )
    return page


BASELINE_JS = r"""({id,allyId})=>{
  const api=__SOV_D__,D=__NAVAL_SIM_DIAG__,snapshot=api.snapshot(id),
    sovA=__SOV_A__.snapshot().ships.find(q=>q.entityId===id),
    physical=__SHIP_EMITTERS_A__.physical().filter(q=>q.owner===id),
    fireControl=q=>/MR[-_ ]?90|OREKH|FRONT DOME|MR[-_ ]?123|VYMPEL|BASS TILT/i
      .test(JSON.stringify(q)),
    search=q=>/MR[-_ ]?710|FREGAT|TOP STEER/i.test(JSON.stringify(q));
  const cleanEmitter=q=>({family:q.family??null,emitterClass:q.emitterClass??null,
    band:q.band??null,frequencyMHz:q.frequencyMHz??null,power:q.power??null,
    rpm:q.rpm??null,double:q.double??null});
  const signature={
    api:{snapshot:typeof api.snapshot,exportState:typeof api.exportState,
      restoreState:typeof api.restoreState,command:typeof api.command},
    profileRevision:snapshot?.profileRevision??null,
    inventory:snapshot?.inventory??null,
    m22:api.exportState(id),
    massKg:sovA?.mass?.massKg??null,
    physicalEmitters:physical.map(cleanEmitter).sort((a,b)=>
      JSON.stringify(a).localeCompare(JSON.stringify(b)))
  };
  return {signature,snapshot,mass:sovA?.mass??null,physicalEmitters:physical,
    prohibitedIdleEmitters:physical.filter(fireControl),
    mr710SearchEmitters:physical.filter(search),
    core:[...__CORE_SELFTEST_FAILURES__],
    faults:[__WIP125_DIAG__.wip150RuntimeFault(),
      __WIP125_DIAG__.wip150PresentationFault()],
    fleetIds:D.exportOperationalStateV48Wip11A().fleet.ships.map(q=>({
      entityId:q.entityId,profileId:q.profileId,
      hasM22:q.ship?.inventory?.m22!=null
    })),allyPresent:!!__AEGIS_ENGAGEMENT_RUNTIME__.ships.get(allyId)};
}"""


LIFECYCLE_JS = r"""({id,allyId,sovProfile})=>{
  const api=__SOV_D__,D=__NAVAL_SIM_DIAG__,clone=value=>structuredClone(value),
    validate=value=>D.validateOperationalStateV48Wip11B(value),
    fingerprint=()=>JSON.stringify(D.operationalImportMutationFingerprintV48Wip11B());
  const initialOperational=D.exportOperationalStateV48Wip11A(),
    initialSovRow=initialOperational.fleet.ships.find(q=>q.entityId===id),
    initialAllyRow=initialOperational.fleet.ships.find(q=>q.entityId===allyId),
    directExport=api.exportState(id),
    validValidation=validate(initialOperational);

  let directRestoreResult=null,directRestoreError=null;
  try{directRestoreResult=api.restoreState(id,clone(directExport));}
  catch(error){directRestoreError=String(error?.message??error);}
  const afterDirectExport=api.exportState(id),afterDirectSnapshot=api.snapshot(id);

  const malformed=clone(initialOperational),
    malformedRow=malformed.fleet.ships.find(q=>q.entityId===id);
  malformedRow.ship.inventory.m22.launchers[0].magazineRounds=999;
  const malformedValidation=validate(malformed),malformedBefore=fingerprint();
  let malformedImport=null,malformedImportError=null;
  try{malformedImport=D.importOperationalStateV48Wip11B(
    malformed,{resetTransient:true});}
  catch(error){malformedImportError=String(error?.message??error);}
  const malformedAfter=fingerprint();

  const nonD=clone(initialOperational),
    nonDRow=nonD.fleet.ships.find(q=>q.entityId===allyId);
  if(nonDRow)nonDRow.ship.inventory.m22=clone(directExport);
  const nonDValidation=nonDRow?validate(nonD):null,nonDBefore=fingerprint();
  let nonDImport=null,nonDImportError=null;
  if(nonDRow){
    try{nonDImport=D.importOperationalStateV48Wip11B(
      nonD,{resetTransient:true});}
    catch(error){nonDImportError=String(error?.message??error);}
  }
  const nonDAfter=fingerprint();

  // Explicit null is not a legacy save.  Only an absent field migrates; a
  // present-but-null SOV_D inventory must fail closed without mutation.
  const explicitNull=clone(initialOperational),
    explicitNullRow=explicitNull.fleet.ships.find(q=>q.entityId===id);
  explicitNullRow.ship.inventory.m22=null;
  const explicitNullValidation=validate(explicitNull),
    explicitNullBefore=fingerprint();
  let explicitNullImport=null,explicitNullImportError=null;
  try{explicitNullImport=D.importOperationalStateV48Wip11B(
    explicitNull,{resetTransient:true});}
  catch(error){explicitNullImportError=String(error?.message??error);}
  const explicitNullAfter=fingerprint();

  // A SOV_C-era fleet save has no m22 field.  Validation and import must
  // accept it, while fresh SOV_D runtime construction supplies the 2x24 load.
  const legacy=clone(initialOperational),
    legacyRow=legacy.fleet.ships.find(q=>q.entityId===id);
  delete legacyRow.ship.inventory.m22;
  const legacyValidation=validate(legacy);
  let legacyImport=null,legacyImportError=null;
  try{legacyImport=D.importOperationalStateV48Wip11B(
    legacy,{resetTransient:true});}
  catch(error){legacyImportError=String(error?.message??error);}
  const legacyImportSummary=legacyImport?{
    validation:legacyImport.validation,
    lifecycle:{schema:legacyImport.lifecycle?.schema??null,
      revision:legacyImport.lifecycle?.revision??null,
      lastEvent:legacyImport.lifecycle?.lastEvent??null,
      entityCounts:legacyImport.lifecycle?.entityCounts??null}
  }:null;
  const migratedSnapshot=api.snapshot(id),migratedExport=api.exportState(id),
    migratedOperational=D.exportOperationalStateV48Wip11A(),
    migratedRow=migratedOperational.fleet.ships.find(q=>q.entityId===id);

  return {
    initial:{sovProfileId:initialSovRow?.profileId??null,
      sovProfileRevision:initialSovRow?.profileRevision??null,
      allyProfileId:initialAllyRow?.profileId??null,directExport,
      operationalM22:initialSovRow?.ship?.inventory?.m22??null},
    valid:{validation:validValidation,restoreResult:directRestoreResult,
      restoreError:directRestoreError,afterExport:afterDirectExport,
      afterInventory:afterDirectSnapshot?.inventory??null,
      exact:JSON.stringify(directExport)===JSON.stringify(afterDirectExport)},
    malformed:{validation:malformedValidation,importResult:malformedImport,
      importError:malformedImportError,mutationFingerprintEqual:
        malformedBefore===malformedAfter},
    nonD:{available:!!nonDRow,profileId:nonDRow?.profileId??null,
      validation:nonDValidation,importResult:nonDImport,
      importError:nonDImportError,
      mutationFingerprintEqual:nonDBefore===nonDAfter},
    explicitNullM22:{validation:explicitNullValidation,
      importResult:explicitNullImport,importError:explicitNullImportError,
      mutationFingerprintEqual:explicitNullBefore===explicitNullAfter},
    legacyMissingM22:{profileId:legacyRow?.profileId??null,
      profileIsSov:legacyRow?.profileId===sovProfile,
      fieldMissing:legacyRow?.ship?.inventory?.m22==null,
      validation:legacyValidation,importResult:legacyImportSummary,
      importError:legacyImportError,inventory:migratedSnapshot?.inventory??null,
      exportState:migratedExport,
      operationalM22:migratedRow?.ship?.inventory?.m22??null},
    core:[...__CORE_SELFTEST_FAILURES__],
    faults:[__WIP125_DIAG__.wip150RuntimeFault(),
      __WIP125_DIAG__.wip150PresentationFault()]
  };
}"""


def run(args: argparse.Namespace) -> dict[str, Any]:
    raw = args.html.read_bytes()
    errors: list[dict[str, str]] = []
    with sync_playwright() as playwright:
        browser = launch(playwright, False)
        first_page = open_scene(browser, raw, errors, "first")
        first = first_page.evaluate(BASELINE_JS, {"id": SOV_ID, "allyId": ALLY_ID})
        lifecycle = first_page.evaluate(
            LIFECYCLE_JS,
            {"id": SOV_ID, "allyId": ALLY_ID, "sovProfile": SOV_PROFILE},
        )
        first_page.close()

        repeat_page = open_scene(browser, raw, errors, "repeat")
        repeat = repeat_page.evaluate(BASELINE_JS, {"id": SOV_ID, "allyId": ALLY_ID})
        repeat_page.close()
        browser.close()

    sig_a = strict(first["signature"])
    sig_b = strict(repeat["signature"])
    inventory = first["snapshot"].get("inventory") or {}
    migrated = lifecycle["legacyMissingM22"]
    migrated_inventory = migrated.get("inventory") or {}
    api_types = first["signature"]["api"]
    checks = {
        "pageErrorsZero": not errors,
        "sovDApiAvailable": all(value == "function" for value in api_types.values()),
        "initialInventory48": inventory == {
            "ready": 2, "magazine": 46, "total": 48, "launched": 0
        },
        "fullLoadMass7940000Kg": abs(
            float(first["mass"]["massKg"]) - EXPECTED_MASS_KG
        ) < 0.001,
        "idleMr90Mr123PhysicalEmitterZero": not first["prohibitedIdleEmitters"],
        "idleMr710SearchEmitterPresent": bool(first["mr710SearchEmitters"]),
        "operationalSaveValid": bool(lifecycle["valid"]["validation"].get("ok")),
        "validM22RoundTripExact": (
            lifecycle["valid"]["restoreError"] is None
            and lifecycle["valid"]["exact"]
            and lifecycle["valid"]["afterInventory"] == inventory
        ),
        "missingM22MigrationAccepted": (
            migrated["fieldMissing"]
            and migrated["profileIsSov"]
            and bool(migrated["validation"].get("ok"))
            and migrated["importError"] is None
        ),
        "missingM22MigrationRestores48": (
            migrated_inventory == {
                "ready": 2, "magazine": 46, "total": 48, "launched": 0
            }
            and migrated.get("operationalM22") is not None
        ),
        "malformedM22Rejected": (
            not lifecycle["malformed"]["validation"].get("ok", False)
            and lifecycle["malformed"]["importError"] is not None
        ),
        "malformedM22RejectAtomic": lifecycle["malformed"][
            "mutationFingerprintEqual"
        ],
        "nonDM22Rejected": (
            lifecycle["nonD"]["available"]
            and not lifecycle["nonD"]["validation"].get("ok", False)
            and lifecycle["nonD"]["importError"] is not None
        ),
        "nonDM22RejectAtomic": lifecycle["nonD"]["mutationFingerprintEqual"],
        "explicitNullM22Rejected": (
            not lifecycle["explicitNullM22"]["validation"].get("ok", False)
            and lifecycle["explicitNullM22"]["importError"] is not None
        ),
        "explicitNullM22RejectAtomic": lifecycle["explicitNullM22"][
            "mutationFingerprintEqual"
        ],
        "coreAndRuntimeFaultFree": (
            not first["core"]
            and all(value is None for value in first["faults"])
            and not lifecycle["core"]
            and all(value is None for value in lifecycle["faults"])
            and not repeat["core"]
            and all(value is None for value in repeat["faults"])
        ),
        "fixedSeedRepeatExact": sig_a == sig_b,
    }
    passed = all(checks.values())
    return {
        "schema": "AEGIS_SOV_D_BROWSER_LIFECYCLE_CONTRACT_1",
        "status": "PASS" if passed else "FAIL",
        "pass": passed,
        "candidate": {
            "path": str(args.html.resolve()),
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        },
        "seed": SEED,
        "scenario": {
            "player": "CG_52_LATE_TICONDEROGA",
            "ally": "DDG_119_LATE_FLIGHT_IIA",
            "enemy": SOV_PROFILE,
            "enemyAircraft": "OFF",
            "targetShip": "NONE",
            "fixedTicksAfterDeparture": 12,
            "trackOrLaunchSyntheticInjectionUsed": False,
            "scope": "LIFECYCLE_MASS_IDLE_EMITTER_SAVE_MIGRATION_ONLY",
        },
        "checks": checks,
        "evidence": {"initial": first, "lifecycle": lifecycle, "repeat": repeat},
        "signature": {
            "firstSha256": hashlib.sha256(sig_a.encode()).hexdigest(),
            "repeatSha256": hashlib.sha256(sig_b.encode()).hexdigest(),
        },
        "pageErrors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "html", nargs="?", type=Path,
        default=ROOT / "Aegis_SIM_v48_WIP_SOV_D.html",
    )
    parser.add_argument(
        "--json", "--json-output", "--output", dest="json_output", type=Path,
        help="write the complete machine-readable report to this path",
    )
    args = parser.parse_args()
    if not args.html.is_file():
        parser.error(f"candidate HTML does not exist: {args.html}")
    report = run(args)
    payload = strict(report)
    if args.json_output:
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(payload, encoding="utf-8")
    print(payload, end="")
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
