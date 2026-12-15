#!/usr/bin/env python3
"""SOV_C save/load and reset lifecycle gate.

This is a diagnostic consumer only.  It exercises the existing operational
save API and the existing lifecycle reset APIs; it does not install hooks or
change the product/save schema.  Direct runtime writes are confined to making
distinct sentinel state before the public save/reset operations are called.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "docs/helicopter/H"))
from browser import launch  # noqa: E402

SOV_ID = "SHIP_SCENARIO_ENEMY_A"
SEED = 1831565813
MOUNT_IDS = ["AK630_PF", "AK630_PA", "AK630_SF", "AK630_SA"]
AMMO_SENTINELS = [1999, 1777, 1234, 42]
RELOAD_SENTINELS = [0.125, 0.25, 0.375, 0.5]
MR123_PORT_MODULE = "MR-123 Vympel 좌현"
AK630_SA_MODULE = "AK-630M 우현 후방"
MR123_PORT_EQUIPMENT = "MR_123_VYMPEL_PORT"


def strict(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def open_scene(browser, raw: bytes, errors: list[str]):
    page = browser.new_page(viewport={"width": 1000, "height": 760})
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
    page.goto("https://aegis.test/sov-c-lifecycle?view3d=0", timeout=90_000)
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
        "window.C55Packaging?.ready&&window.__WIP125_DIAG__&&window.__SOV_C__",
        timeout=120_000,
    )
    page.evaluate(
        """()=>{
          document.getElementById('wip125DepartBtn').click();
          __NAVAL_SIM_DIAG__.ciwsB1Closure.setPaused(true);
          window.requestAnimationFrame=()=>0;
          __NAVAL_SIM_DIAG__.setTerrainDiagBypass(true);
          __NAVAL_SIM_DIAG__.wip13a3SetManualWeather({
            hsM:0,windSpeedMps:0,precipitation01:0
          });
        }"""
    )
    return page


def approx(left: Any, right: Any, eps: float = 1e-10) -> bool:
    return (
        isinstance(left, (int, float))
        and isinstance(right, (int, float))
        and math.isfinite(float(left))
        and math.isfinite(float(right))
        and abs(float(left) - float(right)) <= eps
    )


def mount_map(snapshot: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        str(row.get("id")): row
        for row in snapshot.get("mounts", [])
        if isinstance(row, dict)
    }


def director_map(snapshot: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        str(row.get("id")): row
        for row in snapshot.get("directors", [])
        if isinstance(row, dict)
    }


def mounts_fresh(snapshot: dict[str, Any], baseline: dict[str, Any]) -> bool:
    actual, expected = mount_map(snapshot), mount_map(baseline)
    if set(actual) != set(MOUNT_IDS) or set(expected) != set(MOUNT_IDS):
        return False
    return all(
        actual[mid].get("state") == "IDLE"
        and actual[mid].get("tracking") is False
        and actual[mid].get("firing") is False
        and actual[mid].get("shotCount") == 0
        and actual[mid].get("hitCount") == 0
        and actual[mid].get("muzzleEventSerial") == 0
        and actual[mid].get("holdReason") == "NO_CUE"
        and approx(actual[mid].get("bodyYawRad"), expected[mid].get("bodyYawRad"))
        and approx(actual[mid].get("elevationRad"), 0)
        for mid in MOUNT_IDS
    )


def directors_fresh(snapshot: dict[str, Any], baseline: dict[str, Any]) -> bool:
    actual, expected = director_map(snapshot), director_map(baseline)
    if set(actual) != set(expected) or len(actual) != 2:
        return False
    return all(
        row.get("assignedTrackId") is None
        and row.get("assignedLocalId") is None
        and row.get("localFile") is None
        and row.get("measurementAttempts") == 0
        and row.get("measurementAccepted") == 0
        and approx(row.get("bodyYawRad"), expected[did].get("bodyYawRad"))
        and approx(row.get("elevationRad"), 0)
        and row.get("rngState") == expected[did].get("rngState")
        for did, row in actual.items()
    )


def inventory_values(rows: Any) -> tuple[list[str], list[int], list[float]]:
    if not isinstance(rows, list):
        return [], [], []
    by_id = {
        str(row.get("id")): row
        for row in rows
        if isinstance(row, dict) and row.get("id") is not None
    }
    return (
        list(by_id),
        [int(by_id[mid].get("ammo", -1)) for mid in MOUNT_IDS if mid in by_id],
        [float(by_id[mid].get("reloadTimer", -1)) for mid in MOUNT_IDS if mid in by_id],
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("html", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    raw = args.html.read_bytes()
    errors: list[str] = []

    with sync_playwright() as playwright:
        browser = launch(playwright, False)
        page = open_scene(browser, raw, errors)
        records = page.evaluate(
            """({id,ammo,reloads,mountIds,mrModule,akModule,mrEquipment})=>{
              const D=__NAVAL_SIM_DIAG__;
              const runtime=()=>__AEGIS_ENGAGEMENT_RUNTIME__.ships.get(id);
              const snapshot=()=>__SOV_C__.snapshot(id);
              const clone=x=>JSON.parse(JSON.stringify(x));
              const fleetRow=state=>state.fleet.ships.find(q=>q.entityId===id);
              const compact=s=>({
                schema:s?.schema??null,profileRevision:s?.profileRevision??null,
                mounts:(s?.mounts??[]).map(m=>({
                  id:m.id,ammo:m.ammo,maxAmmo:m.maxAmmo,state:m.state,
                  tracking:m.tracking,firing:m.firing,shotCount:m.shotCount,
                  hitCount:m.hitCount,muzzleEventSerial:m.muzzleEventSerial,
                  bodyYawRad:m.bodyYawRad,elevationRad:m.elevationRad,
                  holdReason:m.holdReason
                })),
                directors:(s?.directors??[]).map(d=>({
                  id:d.id,assignedTrackId:d.assignedTrackId,
                  assignedLocalId:d.assignedLocalId,localFile:d.localFile,
                  measurementAttempts:d.measurementAttempts,
                  measurementAccepted:d.measurementAccepted,
                  bodyYawRad:d.bodyYawRad,elevationRad:d.elevationRad,
                  rngState:d.rngState
                })),
                bullets:s?.bullets??null,projectileHits:s?.projectileHits??null,
                terminalResults:s?.terminalResults??null,events:s?.events??null,
                ticks:s?.ticks??null
              });
              const seedTransient=(r,tag)=>{
                const s=r.weapons.executionD.sovCiwsC;
                r.weapons.closeIn.forEach((m,i)=>{
                  m.state='FIRE';m.tracking=true;m.firing=true;
                  m._bodyYawV1=.31+i;m.turretEl=.12+i;
                  m.turretRate=.71+i;m.turretElRate=.41+i;
                  m._shotAccumulator=.73;m.burstRounds=17+i;
                  m.burstPauseS=2.25;m.shotCount=90+i;m.hitCount=8+i;
                  m.muzzleEventSerial=33+i;m.solution={tag,rangeM:1234+i};
                  m.holdReason='SENTINEL_'+tag;
                });
                s.directors.forEach((d,i)=>{
                  d.assignedTrackId=700+i;
                  d.file={localId:'SENTINEL_'+tag+'_'+i,cmsTrackId:700+i,
                    hits:9,ageS:.1,confirmed:true,quality:.9,source:'TEST'};
                  d.bodyYawRad=.7+i;d.elevationRad=.2+i;
                  d.yawRateRadS=.3;d.pitchRateRadS=.4;
                  d.attempted=10+i;d.accepted=5+i;
                  d.rng.state=(123456+i)>>>0;
                });
                s.events.push({kind:'SENTINEL_'+tag});
                s.terminalResults.push({result:'SENTINEL_'+tag});
                s.projectileHits=4;
              };

              const initialRuntime=runtime(),initial=compact(snapshot());
              initialRuntime.weapons.closeIn.forEach((m,i)=>{
                m.ammo=ammo[i];m.reloadTimer=reloads[i];
              });
              seedTransient(initialRuntime,'SAVE');
              initialRuntime.flooding.setDamage(mrModule,37);
              initialRuntime.flooding.setDamage(akModule,42);
              const emconCommand=__EMCON_B__.command(id,{
                equipmentId:mrEquipment,override:'FORCE_SILENT'
              },'DIAGNOSTIC');
              const beforeSave=compact(snapshot());
              const saved=D.exportOperationalStateV48Wip11A();
              const savedRow=fleetRow(saved);
              const validation=D.validateOperationalStateV48Wip11B(saved);
              const savedInventory=clone(savedRow.ship.inventory.closeIn);
              const savedDamage={
                mr123:savedRow.ship.damage.moduleDamage[mrModule]??null,
                ak630:savedRow.ship.damage.moduleDamage[akModule]??null
              };
              const savedEmcon=clone(savedRow.emconB);

              const invalid=clone(saved),invalidRow=fleetRow(invalid);
              invalidRow.ship.inventory.closeIn[0].maxAmmo=1999;
              const invalidValidation=D.validateOperationalStateV48Wip11B(invalid);
              const fingerprintBefore=JSON.stringify(
                D.operationalImportMutationFingerprintV48Wip11B()
              );
              let invalidImportError=null;
              try{D.importOperationalStateV48Wip11B(invalid,{resetTransient:true});}
              catch(error){invalidImportError=String(error?.message??error);}
              const fingerprintAfter=JSON.stringify(
                D.operationalImportMutationFingerprintV48Wip11B()
              );

              // Move each persistent field away from its saved value.  A valid
              // load must restore the detached save, not the current runtime.
              let r=runtime();
              r.weapons.closeIn.forEach(m=>{m.ammo=0;m.reloadTimer=9;});
              r.flooding.setDamage(mrModule,1);
              r.flooding.setDamage(akModule,2);
              __EMCON_B__.command(id,{
                equipmentId:mrEquipment,override:'FORCE_RADIATE'
              },'DIAGNOSTIC');
              const oldRuntime=r,oldMounts=[...r.weapons.closeIn];
              const oldDirectors=[...r.weapons.executionD.sovCiwsC.directors];
              const loadResult=D.importOperationalStateV48Wip11B(
                saved,{resetTransient:true}
              );
              r=runtime();
              const loaded=compact(snapshot());
              const loadedState=D.exportOperationalStateV48Wip11A();
              const loadedRow=fleetRow(loadedState);
              const loadRefs={
                runtimeRecreated:r!==oldRuntime,
                mountArrayRecreated:r.weapons.closeIn!==oldRuntime.weapons.closeIn,
                mountObjectsRecreated:r.weapons.closeIn.every((m,i)=>m!==oldMounts[i]),
                directorObjectsRecreated:r.weapons.executionD.sovCiwsC.directors
                  .every((d,i)=>d!==oldDirectors[i])
              };
              const loadedPersistent={
                inventory:clone(loadedRow.ship.inventory.closeIn),
                damage:{mr123:r.flooding.readDamage(mrModule),
                  ak630:r.flooding.readDamage(akModule)},
                emcon:clone(loadedRow.emconB)
              };

              // Engagement transient reset is expected to preserve inventory
              // while returning directors and mounts to a clean execution state.
              seedTransient(r,'ENGAGEMENT_RESET');
              const resetBefore=compact(snapshot());
              const resetRuntimeBefore=r,resetMountsBefore=[...r.weapons.closeIn];
              const resetDirectorsBefore=[...r.weapons.executionD.sovCiwsC.directors];
              const resetLifecycle=D.resetEngagementTransientV48Wip11A();
              r=runtime();
              const resetAfter=compact(snapshot());
              const resetRefs={
                runtimePreserved:r===resetRuntimeBefore,
                mountArrayReused:r.weapons.closeIn===resetRuntimeBefore.weapons.closeIn,
                mountObjectsReused:r.weapons.closeIn.every(
                  (m,i)=>m===resetMountsBefore[i]
                ),
                directorObjectsRecreated:r.weapons.executionD.sovCiwsC.directors
                  .every((d,i)=>d!==resetDirectorsBefore[i])
              };

              // Full session reset intentionally creates a fresh deployment;
              // unlike engagement reset it restores the profile load (2000 each).
              const sessionRuntimeBefore=r,sessionMountsBefore=[...r.weapons.closeIn];
              const sessionLifecycle=D.resetEntireSessionV48Wip11A();
              r=runtime();
              const sessionAfter=compact(snapshot());
              const sessionRefs={
                runtimeRecreated:r!==sessionRuntimeBefore,
                mountObjectsRecreated:r.weapons.closeIn.every(
                  (m,i)=>m!==sessionMountsBefore[i]
                )
              };
              const sessionPersistent={
                damage:{mr123:r.flooding.readDamage(mrModule),
                  ak630:r.flooding.readDamage(akModule)},
                emcon:D.exportOperationalStateV48Wip11A().fleet.ships
                  .find(q=>q.entityId===id).emconB
              };

              return {
                api:{
                  exportOperationalState:typeof D.exportOperationalStateV48Wip11A,
                  validateOperationalState:typeof D.validateOperationalStateV48Wip11B,
                  importOperationalState:typeof D.importOperationalStateV48Wip11B,
                  engagementReset:typeof D.resetEngagementTransientV48Wip11A,
                  sessionReset:typeof D.resetEntireSessionV48Wip11A
                },
                initial,beforeSave,emconCommand,
                save:{validation,inventory:savedInventory,damage:savedDamage,
                  emcon:savedEmcon,profileRevision:savedRow.profileRevision},
                invalid:{validation:invalidValidation,
                  importError:invalidImportError,
                  mutationFingerprintEqual:fingerprintBefore===fingerprintAfter},
                load:{validation:loadResult.validation,lifecycle:loadResult.lifecycle,
                  refs:loadRefs,snapshot:loaded,persistent:loadedPersistent},
                engagementReset:{lifecycle:resetLifecycle,refs:resetRefs,
                  before:resetBefore,after:resetAfter},
                sessionReset:{lifecycle:sessionLifecycle,refs:sessionRefs,
                  after:sessionAfter,persistent:sessionPersistent},
                core:[...__CORE_SELFTEST_FAILURES__]
              };
            }""",
            {
                "id": SOV_ID,
                "ammo": AMMO_SENTINELS,
                "reloads": RELOAD_SENTINELS,
                "mountIds": MOUNT_IDS,
                "mrModule": MR123_PORT_MODULE,
                "akModule": AK630_SA_MODULE,
                "mrEquipment": MR123_PORT_EQUIPMENT,
            },
        )
        page.close()
        browser.close()

    checks: dict[str, bool] = {}
    checks["diagnosticApisPresent"] = all(
        value == "function" for value in records.get("api", {}).values()
    )
    initial = records.get("initial") or {}
    save = records.get("save") or {}
    save_inventory = save.get("inventory") or []
    save_ids, save_ammo, save_reload = inventory_values(save_inventory)
    checks["initialFourStableMountIds"] = set(mount_map(initial)) == set(MOUNT_IDS)
    checks["saveSchemaRevisionCurrent"] = (
        initial.get("schema") == "AEGIS_SOV_C_AK630_MR123_1"
        and save.get("profileRevision") == "SOV_C_AK630_MR123_1"
    )
    checks["savePreflightAccepted"] = bool(
        save.get("validation", {}).get("ok")
        and not save.get("validation", {}).get("errors")
        and all(q.get("ok") for q in save.get("validation", {}).get("codecs", []))
    )
    checks["saveContainsExactlyFourMountRows"] = (
        save_ids == MOUNT_IDS and len(save_inventory) == 4
    )
    checks["savePreservesDistinctAmmo"] = save_ammo == AMMO_SENTINELS
    checks["savePreservesReloadTimers"] = all(
        approx(left, right) for left, right in zip(save_reload, RELOAD_SENTINELS)
    ) and len(save_reload) == 4
    checks["saveRowsUseExistingInventorySchemaOnly"] = all(
        set(row) == {"id", "type", "ammo", "maxAmmo", "reloadTimer"}
        and row.get("type") == "GUN"
        and row.get("maxAmmo") == 2000
        for row in save_inventory
    )
    checks["saveExcludesDirectorAndMountTransient"] = all(
        not ({
            "state", "tracking", "firing", "shotCount", "hitCount",
            "muzzleEventSerial", "bodyYawRad", "elevationRad", "localFile",
            "assignedTrackId", "rngState",
        } & set(row))
        for row in save_inventory
    )
    checks["savePreservesDamageModules"] = save.get("damage") == {
        "mr123": 37,
        "ak630": 42,
    }
    checks["savePreservesMr123EmconOverride"] = (
        save.get("emcon", {}).get("equipmentOverride", {}).get(MR123_PORT_EQUIPMENT)
        == "FORCE_SILENT"
    )

    invalid = records.get("invalid") or {}
    invalid_errors = invalid.get("validation", {}).get("errors", [])
    checks["invalidInventoryRejected"] = (
        invalid.get("validation", {}).get("ok") is False
        and "FLEET_WEAPON_D_CIWS_STATE" in invalid_errors
        and "FLEET_WEAPON_D_CIWS_STATE" in str(invalid.get("importError"))
    )
    checks["invalidImportZeroMutation"] = invalid.get("mutationFingerprintEqual") is True

    loaded = records.get("load") or {}
    loaded_snapshot = loaded.get("snapshot") or {}
    loaded_inventory = loaded.get("persistent", {}).get("inventory") or []
    loaded_ids, loaded_ammo, loaded_reload = inventory_values(loaded_inventory)
    checks["loadAccepted"] = bool(loaded.get("validation", {}).get("ok"))
    checks["loadRecreatesRuntimeMountsAndDirectors"] = all(
        loaded.get("refs", {}).values()
    )
    checks["loadRestoresFourAmmoValues"] = (
        loaded_ids == MOUNT_IDS and loaded_ammo == AMMO_SENTINELS
    )
    checks["loadRestoresReloadTimers"] = all(
        approx(left, right) for left, right in zip(loaded_reload, RELOAD_SENTINELS)
    ) and len(loaded_reload) == 4
    checks["loadRestoresDamageModules"] = loaded.get("persistent", {}).get("damage") == {
        "mr123": 37,
        "ak630": 42,
    }
    checks["loadRestoresMr123EmconOverride"] = (
        loaded.get("persistent", {})
        .get("emcon", {})
        .get("equipmentOverride", {})
        .get(MR123_PORT_EQUIPMENT)
        == "FORCE_SILENT"
    )
    checks["loadDirectorsFresh"] = directors_fresh(loaded_snapshot, initial)
    checks["loadMountsFresh"] = mounts_fresh(loaded_snapshot, initial)
    checks["loadTransientCollectionsFresh"] = (
        loaded_snapshot.get("bullets") == 0
        and loaded_snapshot.get("projectileHits") == 0
        and not loaded_snapshot.get("terminalResults")
        and not loaded_snapshot.get("events")
        and loaded_snapshot.get("ticks") == 0
    )

    engagement = records.get("engagementReset") or {}
    engagement_snapshot = engagement.get("after") or {}
    engagement_ammo = [
        mount_map(engagement_snapshot).get(mid, {}).get("ammo") for mid in MOUNT_IDS
    ]
    checks["engagementResetPreservesAmmo"] = engagement_ammo == AMMO_SENTINELS
    checks["engagementResetRecreatesDirectors"] = (
        engagement.get("refs", {}).get("runtimePreserved") is True
        and engagement.get("refs", {}).get("directorObjectsRecreated") is True
        and directors_fresh(engagement_snapshot, initial)
    )
    checks["engagementResetClearsTransientCollections"] = (
        engagement_snapshot.get("bullets") == 0
        and engagement_snapshot.get("projectileHits") == 0
        and not engagement_snapshot.get("terminalResults")
        and not engagement_snapshot.get("events")
        and engagement_snapshot.get("ticks") == 0
    )
    # This is the expected lifecycle assertion and intentionally exposes the
    # current SOV_C blocker instead of approving stale mount execution state.
    checks["engagementResetRecreatesOrFreshensMounts"] = (
        engagement.get("refs", {}).get("mountObjectsReused") is False
        or mounts_fresh(engagement_snapshot, initial)
    )

    session = records.get("sessionReset") or {}
    session_snapshot = session.get("after") or {}
    checks["sessionResetRecreatesRuntimeAndMounts"] = all(
        session.get("refs", {}).values()
    )
    checks["sessionResetRestoresProfileAmmo"] = [
        mount_map(session_snapshot).get(mid, {}).get("ammo") for mid in MOUNT_IDS
    ] == [2000, 2000, 2000, 2000]
    checks["sessionResetDirectorsFresh"] = directors_fresh(session_snapshot, initial)
    checks["sessionResetMountsFresh"] = mounts_fresh(session_snapshot, initial)
    checks["sessionResetClearsDamage"] = session.get("persistent", {}).get("damage") == {
        "mr123": 0,
        "ak630": 0,
    }
    checks["coreAndBrowserFaultFree"] = not records.get("core") and not errors

    blocker = {
        "id": "SOV_C_ENGAGEMENT_RESET_REUSES_AK630_TRANSIENTS",
        "active": not checks["engagementResetRecreatesOrFreshensMounts"],
        "observed": {
            "mountArrayReused": engagement.get("refs", {}).get("mountArrayReused"),
            "mountObjectsReused": engagement.get("refs", {}).get("mountObjectsReused"),
            "after": engagement_snapshot.get("mounts", []),
        },
        "path": [
            "resetEngagementTransientV48Wip11A",
            "resetSpySchedulerState",
            "resetWeaponsD",
            "prepareWeaponsD",
            "sovCPrepareWeaponsC",
            "sovCNewStateC",
        ],
        "cause": (
            "prepareWeaponsD recreates execution/directors but does not recreate "
            "r.weapons.closeIn; sovCNewStateC aliases mounts:r.weapons.closeIn "
            "without resetting AK-630 servo, burst, solution, firing, and counter state"
        ),
        "saveSchemaChangeRequired": False,
    }

    report = {
        "schema": "AEGIS_SOV_C_LIFECYCLE_GATE_1",
        "status": "PASS" if all(checks.values()) and not errors else "BLOCKED",
        "pass": all(checks.values()) and not errors,
        "candidate": {
            "file": args.html.name,
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        },
        "seed": SEED,
        "contract": {
            "saveSchemaChanged": False,
            "saveAuthority": "AEGIS_WEAPON_INVENTORY_D_1 + existing fleet damage/EMCON",
            "saved": ["four AK-630 ammo values", "reload timers", "damage", "EMCON"],
            "resetNotSaved": [
                "MR-123 assignment/local file/RNG execution state",
                "AK-630 servo/burst/solution/firing/counters",
                "projectiles/events/terminal results",
            ],
        },
        "checks": checks,
        "failed": [key for key, value in checks.items() if not value],
        "blockers": [blocker] if blocker["active"] else [],
        "records": records,
        "errors": errors,
    }
    (args.out / "lifecycle.json").write_text(strict(report), encoding="utf-8")
    print(
        json.dumps(
            {
                "status": report["status"],
                "pass": report["pass"],
                "checks": len(checks),
                "failed": report["failed"],
                "blockers": [q["id"] for q in report["blockers"]],
                "errors": errors,
            },
            ensure_ascii=False,
        ),
        flush=True,
    )
    raise SystemExit(0 if report["pass"] else 1)


if __name__ == "__main__":
    main()
