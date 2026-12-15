#!/usr/bin/env python3
"""SOV_C AK-630/MR-123 profile, authority, EMCON and damage gate.

No track, sensor return, fire command or hit is injected here.  The suite only
deploys the production NPC, uses existing EMCON/damage ports, and reads detached
diagnostic snapshots.  Natural combat is covered by verify_combat.py.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "docs/helicopter/H"))
from browser import launch  # noqa: E402

SOV_ID = "SHIP_SCENARIO_ENEMY_A"
SEED = 1831565813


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
    page.goto("https://aegis.test/sov-c-ciws?view3d=0", timeout=90_000)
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
        "window.C55Packaging?.ready&&window.__WIP125_DIAG__", timeout=120_000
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


def rows(value: Any, *names: str) -> list[dict[str, Any]]:
    if not isinstance(value, dict):
        return []
    for name in names:
        found = value.get(name)
        if isinstance(found, list):
            return [row for row in found if isinstance(row, dict)]
    return rows(value.get("ciws"), *names) if isinstance(value.get("ciws"), dict) else []


def side(row: dict[str, Any]) -> str | None:
    value = str(row.get("side", "")).upper()
    if value in {"PORT", "STARBOARD"}:
        return value
    name = " ".join(
        str(row.get(key, ""))
        for key in ("id", "equipmentId", "label", "moduleName", "providerId")
    ).upper()
    if "PORT" in name or any(x in name for x in ("BASSTILT1", "AK630PF", "AK630PA")):
        return "PORT"
    if "STARBOARD" in name or any(x in name for x in ("BASSTILT2", "AK630SF", "AK630SA")):
        return "STARBOARD"
    return None


def identifier(row: dict[str, Any]) -> str:
    return str(row.get("id") or row.get("equipmentId") or row.get("moduleName") or "")


def equipment_id(row: dict[str, Any]) -> str:
    return str(row.get("equipmentId") or row.get("id") or "")


def provider(row: dict[str, Any]) -> str:
    return str(
        row.get("providerId")
        or row.get("fireControlProviderId")
        or row.get("directorId")
        or ""
    )


def decision_allowed(row: dict[str, Any]) -> bool | None:
    decision = row.get("decision")
    if isinstance(decision, dict) and isinstance(decision.get("allowed"), bool):
        return decision["allowed"]
    for key in ("allowed", "providerAllowed", "operational"):
        if isinstance(row.get(key), bool):
            return row[key]
    health = row.get("health01")
    return health > 0 if isinstance(health, (int, float)) else None


def entry_rows(registry: Any) -> list[dict[str, Any]]:
    if isinstance(registry, list):
        return [row for row in registry if isinstance(row, dict)]
    if isinstance(registry, dict) and isinstance(registry.get("entries"), list):
        return [row for row in registry["entries"] if isinstance(row, dict)]
    return []


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("html", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    raw = args.html.read_bytes()
    errors: list[str] = []
    records: dict[str, Any] = {}
    checks: dict[str, bool] = {}

    with sync_playwright() as playwright:
        browser = launch(playwright, False)
        page = open_scene(browser, raw, errors)
        initial = page.evaluate(
            """id=>{
              const d=__NAVAL_SIM_DIAG__,api=window.__SOV_C__,r=__AEGIS_ENGAGEMENT_RUNTIME__.ships.get(id);
              const call=(name,...args)=>typeof api?.[name]==='function'?api[name](...args):null;
              return {
                api:{present:!!api,schema:api?.schema??null,methods:api?Object.keys(api).sort():[]},
                snapshot:call('snapshot',id),spec:call('spec'),profile:call('profile'),emitters:call('emitters'),
                physicalEmitters:__SHIP_EMITTERS_A__.physical().filter(q=>q.owner===id),
                emitterValidation:__SHIP_EMITTERS_A__.validate('SOVREMENNY_956'),
                sov:__SOV_A__.snapshot().ships.find(q=>q.entityId===id)??__SOV_A__.snapshot().ships[0]??null,
                weapons:d.weaponsSnapshotD().ships.find(q=>q.entityId===id)??null,
                defense:d.defenseSnapshotE().ships.find(q=>q.entityId===id)??null,
                deny:{mode:d.fleetCommandG(id,{action:'MODE',mode:'AUTO'}),sm2:d.weaponCommandD(id,{weapon:'SM2',trackId:1,observerShipId:id}),harpoon:d.weaponCommandD(id,{weapon:'HARPOON',trackId:1,observerShipId:id}),gun:d.weaponCommandD(id,{weapon:'GUN',trackId:1,observerShipId:id}),ak630:d.weaponCommandD(id,{weapon:'AK630',trackId:1,observerShipId:id})},
                core:[...__CORE_SELFTEST_FAILURES__],runtimeFault:__WIP125_DIAG__.wip150RuntimeFault(),presentationFault:__WIP125_DIAG__.wip150PresentationFault(),runtimePresent:!!r
              };
            }""",
            SOV_ID,
        )
        records["initial"] = initial

        snapshot = initial.get("snapshot") or {}
        spec = initial.get("spec") or snapshot
        mounts = rows(snapshot, "mounts", "ak630Mounts") or rows(spec, "mounts", "ak630Mounts")
        directors = rows(snapshot, "directors", "providers", "mr123Directors") or rows(
            spec, "directors", "providers", "mr123Directors"
        )

        checks["apiPresent"] = bool(initial["api"]["present"] and snapshot)
        checks["apiSnapshotDetachedContract"] = snapshot.get("truthFieldsExposed") is False
        checks["fourAk630Mounts"] = len(mounts) == 4
        checks["twoMr123Directors"] = len(directors) == 2
        checks["twoMountsPerSide"] = all(
            sum(side(row) == value for row in mounts) == 2
            for value in ("PORT", "STARBOARD")
        )
        checks["oneDirectorPerSide"] = all(
            sum(side(row) == value for row in directors) == 1
            for value in ("PORT", "STARBOARD")
        )
        director_ids = {
            value
            for row in directors
            for value in (identifier(row), equipment_id(row))
            if value
        }
        provider_rows = {
            value: row
            for row in directors
            for value in (identifier(row), equipment_id(row))
            if value
        }
        checks["allMountsExternallyDirected"] = bool(mounts) and all(
            provider(row) in director_ids and side(row) == side(provider_rows[provider(row)])
            for row in mounts
        )
        checks["mountRadarAndEmitterAbsent"] = bool(mounts) and all(
            row.get("integralSearchRadar") is False
            and row.get("integralTrackingRadar") is False
            and row.get("physicalEmitter") is False
            for row in mounts
        )
        checks["directorCapacityAndEmitter"] = bool(directors) and all(
            row.get("physicalEmitter") is True
            and int(row.get("channelCapacity", 0)) == 1
            and int(row.get("pairedMountCapacity", 0)) == 2
            for row in directors
        )
        serialized = json.dumps({"snapshot": snapshot, "spec": spec}, sort_keys=True)
        checks["noBlock1bInheritance"] = all(
            token not in serialized.upper() for token in ("BLOCK1B", "MK244", "PHALANX_INTEGRAL")
        )
        checks["noTruthReferenceInPublicSnapshot"] = not any(
            token in serialized for token in ("truthRef", "_truthObject", "objectId")
        )

        profile_registry = (
            ((initial.get("profile") or {}).get("equipment") or {}).get("emitters")
            if isinstance(initial.get("profile"), dict)
            else None
        )
        registry = entry_rows(initial.get("emitters")) or entry_rows(profile_registry)
        mr123 = [row for row in registry if "MR" in equipment_id(row).upper() and "123" in equipment_id(row)]
        ak630 = [row for row in registry if "AK" in equipment_id(row).upper() and "630" in equipment_id(row)]
        checks["registryHasTwoMr123Emitters"] = len(mr123) == 2 and all(
            row.get("physicalEmission") is True and row.get("category") == "FIRE_CONTROL"
            for row in mr123
        )
        checks["registryHasNoAk630Emitter"] = not ak630
        checks["emitterRegistryValid"] = bool(initial.get("emitterValidation", {}).get("ok"))

        weapons = initial.get("weapons") or {}
        sov_weapons = (initial.get("sov") or {}).get("weapons") or {}
        checks["runtimeInventoryFourMounts"] = len(weapons.get("closeIn") or []) == 4
        checks["offensiveInventoryStillEmpty"] = (
            not sov_weapons.get("guns")
            and not sov_weapons.get("mk36")
            and not any((sov_weapons.get("vls") or {}).values())
            and not (sov_weapons.get("harpoon") or {}).get("tubes")
        )
        # SOV_C is an NPC-only autonomous close-in subsystem; it deliberately
        # does not enable the player/tactical MODE command or the full OODA
        # surface.  Prove that no MODE command was needed, then below prove its
        # fixed-step runtime continued to advance.
        checks["closeInAutonomousWithoutModeCommand"] = (
            isinstance(snapshot.get("ticks"), (int, float))
            and not initial["deny"]["mode"].get("ok", False)
        )
        checks["attackCommandsRemainClosed"] = all(
            not initial["deny"][key].get("ok", False)
            for key in ("mode", "sm2", "harpoon", "gun", "ak630")
        )

        port = next((row for row in directors if side(row) == "PORT"), None)
        port_equipment = equipment_id(port or {})
        module_name = str((port or {}).get("moduleName") or (port or {}).get("name") or port_equipment)
        if port_equipment and module_name:
            controls = page.evaluate(
                """({id,equipmentId,moduleName})=>{
                  const d=__NAVAL_SIM_DIAG__,api=__SOV_C__,snap=()=>api.snapshot(id),physical=()=>__SHIP_EMITTERS_A__.physical().filter(q=>q.owner===id);
                  const before=snap(),silent=__EMCON_B__.command(id,{equipmentId,override:'FORCE_SILENT'},'DIAGNOSTIC');d.stepTicks(120);const forced=snap(),forcedPhysical=physical();
                  const inherited=__EMCON_B__.command(id,{equipmentId,override:'INHERIT'},'DIAGNOSTIC');d.stepTicks(120);const resumed=snap();
                  const masterSilent=d.fleetCommandG(id,{action:'EMCON',enabled:true});d.stepTicks(120);const master=snap(),masterFregat=__SOV_B__.snapshot(id);
                  const masterResume=d.fleetCommandG(id,{action:'EMCON',enabled:false});d.stepTicks(120);const afterMaster=snap();
                  const r=__AEGIS_ENGAGEMENT_RUNTIME__.ships.get(id);r.flooding.setDamage(moduleName,100);d.stepTicks(120);const damaged=snap(),damagedPhysical=physical();
                  return {before,commands:{silent,inherited,masterSilent,masterResume},forced,forcedPhysical,resumed,master,masterFregat,afterMaster,damaged,damagedPhysical,core:[...__CORE_SELFTEST_FAILURES__]};
                }""",
                {"id": SOV_ID, "equipmentId": port_equipment, "moduleName": module_name},
            )
        else:
            controls = {"apiError": "PORT_DIRECTOR_ID_OR_MODULE_MISSING"}
        records["controls"] = controls

        if "apiError" not in controls:
            forced = rows(controls.get("forced"), "directors", "providers", "mr123Directors")
            resumed = rows(controls.get("resumed"), "directors", "providers", "mr123Directors")
            master = rows(controls.get("master"), "directors", "providers", "mr123Directors")
            damaged = rows(controls.get("damaged"), "directors", "providers", "mr123Directors")
            fp = next((row for row in forced if side(row) == "PORT"), {})
            fs = next((row for row in forced if side(row) == "STARBOARD"), {})
            rp = next((row for row in resumed if side(row) == "PORT"), {})
            dp = next((row for row in damaged if side(row) == "PORT"), {})
            ds = next((row for row in damaged if side(row) == "STARBOARD"), {})
            checks["equipmentOverrideExact"] = (
                bool(controls["commands"]["silent"].get("ok"))
                and decision_allowed(fp) is False
                and decision_allowed(fs) is not False
                and bool(controls["commands"]["inherited"].get("ok"))
                and decision_allowed(rp) is not False
            )
            checks["closeInFixedStepAdvancedWithoutModeCommand"] = (
                isinstance(controls.get("forced", {}).get("ticks"), (int, float))
                and controls["forced"]["ticks"] > snapshot.get("ticks", -1)
            )
            checks["masterEmconStopsBothDirectorsAndFregat"] = (
                bool(controls["commands"]["masterSilent"].get("ok"))
                and len(master) == 2
                and all(decision_allowed(row) is False for row in master)
                and controls.get("masterFregat", {}).get("decision", {}).get("allowed") is False
            )
            checks["masterEmconResumes"] = bool(controls["commands"]["masterResume"].get("ok")) and all(
                decision_allowed(row) is not False
                for row in rows(controls.get("afterMaster"), "directors", "providers", "mr123Directors")
            )
            checks["directorDamageIsSideLocal"] = (
                decision_allowed(dp) is False and decision_allowed(ds) is not False
            )
            checks["controlCoreFaultFree"] = not controls.get("core")
        else:
            for key in (
                "equipmentOverrideExact",
                "closeInFixedStepAdvancedWithoutModeCommand",
                "masterEmconStopsBothDirectorsAndFregat",
                "masterEmconResumes",
                "directorDamageIsSideLocal",
                "controlCoreFaultFree",
            ):
                checks[key] = False

        checks["initialFaultFree"] = (
            not initial.get("core")
            and initial.get("runtimeFault") is None
            and initial.get("presentationFault") is None
            and not errors
        )
        page.close()
        browser.close()

    report = {
        "schema": "AEGIS_SOV_C_CIWS_CONTRACT_GATE_1",
        "pass": all(checks.values()) and not errors,
        "candidate": {"file": args.html.name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()},
        "seed": SEED,
        "checks": checks,
        "records": records,
        "errors": errors,
    }
    (args.out / "ciws.json").write_text(strict(report))
    print(json.dumps({"pass": report["pass"], "checks": len(checks), "failed": [key for key, value in checks.items() if not value], "errors": errors}, ensure_ascii=False), flush=True)
    raise SystemExit(0 if report["pass"] else 1)


if __name__ == "__main__":
    main()
