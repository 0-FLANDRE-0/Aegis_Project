#!/usr/bin/env python3
"""Natural MR-710 detection, EMCON, damage, save and determinism gates."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "docs/helicopter/H"))
from browser import launch

SOV_ID = "SHIP_SCENARIO_ENEMY_A"
SEED = 1831565813


def open_scene(browser, raw: bytes, errors: list[str], *, aircraft: bool):
    page = browser.new_page(viewport={"width": 1000, "height": 760})
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.add_init_script(f"window.__NAVAL_SIM_SEED__={SEED};")
    page.route("https://aegis.test/**", lambda route: route.fulfill(body=raw, content_type="text/html"))
    page.goto("https://aegis.test/sov-b?view3d=0", timeout=90_000)
    page.wait_for_selector("#aegisShipConfirmBtn", timeout=90_000)
    root = page.locator("[data-deployment-a]:visible")
    root.locator("[data-ally-choice]").select_option("NONE")
    root.locator("[data-enemy-choice]").select_option("SOVREMENNY_956")
    root.locator("[data-target-choice]").select_option("NONE")
    root.locator("[data-enemy-aircraft-choice]").select_option("ON" if aircraft else "OFF")
    root.locator("[data-enemy-emcon]").select_option("ACTIVE")
    page.locator("#aegisShipSelect").select_option("DDG_119_LATE_FLIGHT_IIA")
    page.locator("#aegisShipConfirmBtn").click()
    page.wait_for_function("window.C55Packaging?.ready&&window.__WIP125_DIAG__", timeout=120_000)
    page.evaluate("""()=>{document.getElementById('wip125DepartBtn').click();__NAVAL_SIM_DIAG__.ciwsB1Closure.setPaused(true);window.requestAnimationFrame=()=>0;__NAVAL_SIM_DIAG__.setTerrainDiagBypass(true);}""")
    return page


def step(page, ticks: int) -> None:
    for _ in range(ticks // 600): page.evaluate("__NAVAL_SIM_DIAG__.stepTicks(600)")
    if ticks % 600: page.evaluate(f"__NAVAL_SIM_DIAG__.stepTicks({ticks % 600})")


def natural_signature(page) -> dict:
    return page.evaluate("""()=>{
      const s=__SOV_B__.snapshot(), truth=__NAVAL_SIM_DIAG__.trackingTruthAudit(),
        emitter=__SHIP_EMITTERS_A__.physical().filter(q=>q.owner==='SHIP_SCENARIO_ENEMY_A'),
        esm=__ESM_A__.snapshot().contacts.filter(q=>q.type==='MR-710 FREGAT-MA / TOP STEER');
      return {snapshot:s,truthAirCount:truth.air.length,emitter,esm,core:__CORE_SELFTEST_FAILURES__};
    }""")


def main() -> None:
    parser = argparse.ArgumentParser(); parser.add_argument("html", type=Path); parser.add_argument("out", type=Path)
    args = parser.parse_args(); args.out.mkdir(parents=True, exist_ok=True)
    raw = args.html.read_bytes(); errors: list[str] = []; checks: dict[str, bool] = {}; records: dict[str, object] = {}
    with sync_playwright() as playwright:
        browser = launch(playwright, False)

        first = open_scene(browser, raw, errors, aircraft=True); step(first, 4800); a = natural_signature(first)
        records["naturalA"] = a; s = a["snapshot"]; tracks = s["tracks"]
        air = [row for row in tracks if row["classification"] == "AIR"]
        surface = [row for row in tracks if row["classification"] == "SURFACE"]
        serialized_tracks = json.dumps(tracks, sort_keys=True)
        checks["naturalTruthAircraftSpawned"] = a["truthAirCount"] == 14
        checks["naturalAirDetection"] = len(air) >= 8 and sum(row["confirmed"] for row in air) >= 8
        checks["naturalSurfaceDetection"] = len(surface) >= 1 and any(row["confirmed"] for row in surface)
        checks["boundedActiveTrackPicture"] = len(tracks) <= min(40, a["truthAirCount"] + 2)
        checks["mr710MeasurementSources"] = bool(tracks) and all(str(row["source"]).startswith("MR710_FREGAT_MA_") for row in tracks)
        checks["anonymousTrackFacade"] = not any(token in serialized_tracks for token in ["truthRef", "objectId", "entityId", "_truthObject", "profileId"])
        checks["covarianceFinite"] = all(len(row["covariance"]) == 36 and all(math.isfinite(v) for v in row["covariance"]) and all(row["covariance"][i * 6 + i] > 0 for i in range(6)) for row in tracks)
        checks["naturalStatsHealthy"] = s["stats"]["plots"] > 200 and s["stats"]["associated"] > s["stats"]["initiated"] and s["stats"]["rejected"] == 0
        checks["physicalEmitterExact"] = len(a["emitter"]) == 1 and a["emitter"][0]["family"] == "MR-710 FREGAT-MA / TOP STEER" and a["emitter"][0]["band"] == "S" and a["emitter"][0]["rpm"] == 12
        checks["sensorCoreFaultFree"] = not a["core"]
        first.close()

        repeat = open_scene(browser, raw, errors, aircraft=True); step(repeat, 4800); b = natural_signature(repeat)
        records["naturalB"] = b
        checks["fixedSeedBitExact"] = json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
        repeat.close()

        control = open_scene(browser, raw, errors, aircraft=False); step(control, 600)
        before = control.evaluate("""()=>({s:__SOV_B__.snapshot(),esm:__ESM_A__.snapshot(),profile:__SOV_B__.profile(),registry:__SHIP_EMITTERS_A__.validate('SOVREMENNY_956'),emcon:__EMCON_B__.snapshot('SHIP_SCENARIO_ENEMY_A'),sov:__SOV_A__.snapshot().ships[0],denyMode:__NAVAL_SIM_DIAG__.fleetCommandG('SHIP_SCENARIO_ENEMY_A',{action:'MODE',mode:'AUTO'}),denyFire:__NAVAL_SIM_DIAG__.weaponCommandD('SHIP_SCENARIO_ENEMY_A',{weapon:'SM2',trackId:1,observerShipId:'SHIP_SCENARIO_ENEMY_A'})})""")
        silent_command = control.evaluate("__NAVAL_SIM_DIAG__.fleetCommandG('SHIP_SCENARIO_ENEMY_A',{action:'EMCON',enabled:true})")
        step(control, 600); silent = control.evaluate("()=>({s:__SOV_B__.snapshot(),emit:__SHIP_EMITTERS_A__.physical().filter(q=>q.owner==='SHIP_SCENARIO_ENEMY_A')})")
        resume_command = control.evaluate("__NAVAL_SIM_DIAG__.fleetCommandG('SHIP_SCENARIO_ENEMY_A',{action:'EMCON',enabled:false})")
        step(control, 600); resumed = control.evaluate("()=>({s:__SOV_B__.snapshot(),emit:__SHIP_EMITTERS_A__.physical().filter(q=>q.owner==='SHIP_SCENARIO_ENEMY_A')})")
        equipment_silent = control.evaluate("__EMCON_B__.command('SHIP_SCENARIO_ENEMY_A',{equipmentId:'MR_710_FREGAT_MA',override:'FORCE_SILENT'},'DIAGNOSTIC')")
        step(control, 120); forced = control.evaluate("__SOV_B__.snapshot()")
        equipment_resume = control.evaluate("__EMCON_B__.command('SHIP_SCENARIO_ENEMY_A',{equipmentId:'MR_710_FREGAT_MA',override:'INHERIT'},'DIAGNOSTIC')")
        step(control, 120); inherited = control.evaluate("__SOV_B__.snapshot()")
        damage = control.evaluate("""()=>{const r=__AEGIS_ENGAGEMENT_RUNTIME__.ships.get('SHIP_SCENARIO_ENEMY_A');r.flooding.setDamage('MR-710 Fregat-MA',100);__NAVAL_SIM_DIAG__.stepTicks(120);return {s:__SOV_B__.snapshot(),emit:__SHIP_EMITTERS_A__.physical().filter(q=>q.owner===r.entityId)};}""")
        save = control.evaluate("""()=>{const d=__NAVAL_SIM_DIAG__,id='SHIP_SCENARIO_ENEMY_A';d.fleetCommandG(id,{action:'EMCON',enabled:true});const state=d.exportOperationalStateV48Wip11A(),validation=d.validateOperationalStateV48Wip11A(state),restored=d.importOperationalStateV48Wip11A(state),after=d.exportOperationalStateV48Wip11A(),ship=after.fleet.ships.find(q=>q.entityId===id);return {validation,restored:{ok:restored.validation.ok},damage:ship.ship.damage.moduleDamage['MR-710 Fregat-MA'],snapshot:__SOV_B__.snapshot()};}""")
        post_damage_resume = control.evaluate("""()=>{__NAVAL_SIM_DIAG__.fleetCommandG('SHIP_SCENARIO_ENEMY_A',{action:'EMCON',enabled:false});__NAVAL_SIM_DIAG__.stepTicks(120);return __SOV_B__.snapshot();}""")
        records["control"] = {"before": before, "commands": {"silent": silent_command, "resume": resume_command, "equipmentSilent": equipment_silent, "equipmentResume": equipment_resume}, "silent": silent, "resumed": resumed, "forced": forced, "inherited": inherited, "damage": damage, "save": save, "postDamageResume": post_damage_resume}
        mr710_contacts = [row for row in before["esm"]["contacts"] if row["type"] == "MR-710 FREGAT-MA / TOP STEER"]
        checks["scanRateAndTwinPanels"] = before["s"]["dwells"] == 400 and abs(before["s"]["angleRad"]) < 1e-9
        checks["esmSinglePhysicalContact"] = len(mr710_contacts) == 1 and mr710_contacts[0]["hits"] >= 90
        checks["masterEmconStopsScanAndEmission"] = silent_command["ok"] and silent["s"]["dwells"] == before["s"]["dwells"] and abs(silent["s"]["angleRad"] - before["s"]["angleRad"]) < 1e-12 and not silent["emit"] and silent["s"]["decision"]["reason"] == "MASTER_SILENT"
        checks["masterEmconResume"] = resume_command["ok"] and resumed["s"]["dwells"] == before["s"]["dwells"] + 400 and len(resumed["emit"]) == 1
        checks["equipmentOverrideExact"] = equipment_silent["ok"] and forced["dwells"] == resumed["s"]["dwells"] and forced["decision"]["reason"] == "OVERRIDE_SILENT" and equipment_resume["ok"] and inherited["dwells"] > forced["dwells"]
        checks["physicalDamageStopsSensor"] = not damage["emit"] and damage["s"]["dwells"] == inherited["dwells"] and damage["s"]["decision"]["reason"] == "DAMAGE"
        checks["saveRestoreEmconAndDamage"] = save["validation"]["ok"] and save["restored"]["ok"] and save["damage"] == 100 and save["snapshot"]["emcon"] and save["snapshot"]["decision"]["reason"] == "DAMAGE" and post_damage_resume["decision"]["reason"] == "DAMAGE"
        inventory = before["sov"]["weapons"]
        checks["weaponsRemainAbsent"] = not inventory["guns"] and not inventory["closeIn"] and not inventory["mk36"] and not any(inventory["vls"].values()) and not inventory["harpoon"]["tubes"] and not before["sov"]["attackActive"]
        checks["combatCommandsRemainClosed"] = not before["denyMode"]["ok"] and not before["denyFire"]["ok"]
        checks["profileAndBindingValid"] = before["profile"]["capabilities"]["sensors"] and not before["profile"]["capabilities"]["weapons"] and before["registry"]["ok"] and before["emcon"]["validation"]["ok"]
        checks["noUnexpectedPageErrors"] = not errors and not control.evaluate("__CORE_SELFTEST_FAILURES__")
        control.close(); browser.close()

    report = {"schema": "AEGIS_SOV_B_SENSOR_GATE_1", "pass": all(checks.values()) and not errors, "checks": checks, "records": records, "errors": errors, "htmlSha256": hashlib.sha256(raw).hexdigest()}
    (args.out / "sensor.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"pass": report["pass"], "checks": len(checks), "failed": [key for key, value in checks.items() if not value], "errors": errors}, ensure_ascii=False))
    raise SystemExit(0 if report["pass"] else 1)


if __name__ == "__main__":
    main()
