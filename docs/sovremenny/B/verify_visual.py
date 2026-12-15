#!/usr/bin/env python3
"""SOV_B software-WebGL MR-710 hierarchy and read-only presentation gate."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "docs/helicopter/H"))
from browser import launch, load_fleet


def main() -> None:
    parser = argparse.ArgumentParser(); parser.add_argument("html", type=Path); parser.add_argument("out", type=Path)
    args = parser.parse_args(); args.out.mkdir(parents=True, exist_ok=True)
    raw = args.html.read_bytes(); errors: list[str] = []; checks: dict[str, bool] = {}; records: dict[str, object] = {}
    with sync_playwright() as playwright:
        browser = launch(playwright, True)
        page = load_fleet(browser, raw, enemy="SOVREMENNY_956", width=900, height=700, errors=errors)
        page.evaluate("""()=>{window.requestAnimationFrame=window.requestAnimationFrame;const d=__NAVAL_SIM_DIAG__,r=__AEGIS_ENGAGEMENT_RUNTIME__.ships.get('SHIP_SCENARIO_ENEMY_A');d.setTerrainDiagBypass(true);d.wip13a3SetManualWeather({hsM:0,windSpeedMps:0,precipitation01:0});r.dynamics.haltHorizontalContact();Object.assign(r.navigation,{speed:0,targetSpeedKt:0,vx:0,vy:0});d.stepTicks(30);}""")
        page.evaluate("""async()=>{const v=__WIP148_3D_VIEW__;await v.open();v.c12ApplyPreset('LOW');v.focusPhysicalShipB('SHIP_SCENARIO_ENEMY_A');v.orbit.distance=210;}""")
        page.wait_for_function("__WIP148_3D_VIEW__.navalShipPresentersB.has('SHIP_SCENARIO_ENEMY_A')", timeout=90_000)
        # The simulation is deliberately paused.  Synchronize the read-only
        # presentation explicitly instead of waiting for an arbitrary RAF.
        # A throttled headless runner can otherwise leave the antenna exactly
        # one render frame behind the fixed-step sensor state.
        page.evaluate("__WIP148_3D_VIEW__.render(performance.now())")
        active = page.evaluate("""()=>{const v=__WIP148_3D_VIEW__,p=v.navalShipPresentersB.get('SHIP_SCENARIO_ENEMY_A'),n=p._sovAssetA.nodes.get('fregat_yaw');return {audit:v.physicalFleetAuditB(),rotation:n.rotation.y,visible:n.visible,position:{x:n.position.x,y:n.position.y,z:n.position.z},snapshot:__SOV_B__.snapshot()};}""")
        page.screenshot(path=str(args.out / "mr710-active.png"))
        page.evaluate("()=>{__NAVAL_SIM_DIAG__.stepTicks(30);__WIP148_3D_VIEW__.render(performance.now());}")
        moved = page.evaluate("""()=>{const p=__WIP148_3D_VIEW__.navalShipPresentersB.get('SHIP_SCENARIO_ENEMY_A'),n=p._sovAssetA.nodes.get('fregat_yaw');return {rotation:n.rotation.y,visible:n.visible,snapshot:__SOV_B__.snapshot()};}""")
        page.evaluate("()=>{__NAVAL_SIM_DIAG__.fleetCommandG('SHIP_SCENARIO_ENEMY_A',{action:'EMCON',enabled:true});__NAVAL_SIM_DIAG__.stepTicks(60);__WIP148_3D_VIEW__.render(performance.now());}")
        silent = page.evaluate("""()=>{const p=__WIP148_3D_VIEW__.navalShipPresentersB.get('SHIP_SCENARIO_ENEMY_A'),n=p._sovAssetA.nodes.get('fregat_yaw');return {rotation:n.rotation.y,visible:n.visible,snapshot:__SOV_B__.snapshot()};}""")
        page.screenshot(path=str(args.out / "mr710-emcon.png"))
        read_only = page.evaluate("""()=>{const d=__NAVAL_SIM_DIAG__,v=__WIP148_3D_VIEW__,before=JSON.stringify(d.operationalImportMutationFingerprintV48Wip11B());for(let i=0;i<8;i++)v.renderer.render(v.scene,v.camera);v.renderer.getContext().finish();return {same:before===JSON.stringify(d.operationalImportMutationFingerprintV48Wip11B()),glError:v.renderer.getContext().getError()};}""")
        damaged = page.evaluate("""()=>{const r=__AEGIS_ENGAGEMENT_RUNTIME__.ships.get('SHIP_SCENARIO_ENEMY_A'),v=__WIP148_3D_VIEW__,p=v.navalShipPresentersB.get(r.entityId),sync=p.syncShipFittings;p.syncShipFittings=function(st){this._lastSovBRadar=JSON.parse(JSON.stringify(st.radar));return sync.call(this,st);};r.flooding.setDamage('MR-710 Fregat-MA',100);__NAVAL_SIM_DIAG__.fleetCommandG(r.entityId,{action:'EMCON',enabled:false});__NAVAL_SIM_DIAG__.stepTicks(1);v.render(performance.now());return __SOV_B__.snapshot();}"""); page.wait_for_timeout(300)
        damaged_visual = page.evaluate("""()=>{const r=__AEGIS_ENGAGEMENT_RUNTIME__.ships.get('SHIP_SCENARIO_ENEMY_A'),p=__WIP148_3D_VIEW__.navalShipPresentersB.get(r.entityId),n=p._sovAssetA.nodes.get('fregat_yaw');return {visible:n.visible,rotation:n.rotation.y,renderRadar:p._lastSovBRadar??null,moduleDamage:r.flooding.readDamage('MR-710 Fregat-MA')};}""")
        page.screenshot(path=str(args.out / "mr710-damaged.png"))
        records.update(active=active, moved=moved, silent=silent, readOnly=read_only, damaged=damaged, damagedVisual=damaged_visual)
        contract = active["audit"]["roots"][0]["contract"]
        checks["sourceModelAndHierarchy"] = contract["pass"] and contract["sourceTriangles"] == 48925 and contract["checks"]["nonSensorNodesParked"] and contract["checks"]["fregatPresentationOnly"]
        checks["registeredNodePresent"] = active["visible"] and all(abs(active["position"][key]) < 100 for key in ["x", "y", "z"])
        checks["rotationFollowsSimulation"] = abs(moved["rotation"] - active["rotation"]) > .3 and abs(moved["rotation"] + moved["snapshot"]["angleRad"]) < 1e-6
        checks["emconFreezesVisualAndSimulation"] = abs(silent["rotation"] - moved["rotation"]) < 1e-9 and silent["snapshot"]["dwells"] == moved["snapshot"]["dwells"]
        checks["renderReadOnly"] = read_only["same"] and read_only["glError"] == 0
        checks["damageHidesAntenna"] = damaged["decision"]["reason"] == "DAMAGE" and not damaged_visual["visible"]
        checks["noPageOrCoreErrors"] = not errors and not page.evaluate("__CORE_SELFTEST_FAILURES__")
        page.close(); browser.close()

    report = {"schema": "AEGIS_SOV_B_VISUAL_GATE_1", "pass": all(checks.values()) and not errors, "checks": checks, "records": records, "errors": errors, "htmlSha256": hashlib.sha256(raw).hexdigest(), "limits": "SwiftShader software WebGL verifies hierarchy, transforms and GL health; it is not a physical-phone GPU benchmark."}
    (args.out / "visual.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"pass": report["pass"], "checks": len(checks), "failed": [key for key, value in checks.items() if not value], "errors": errors}, ensure_ascii=False))
    raise SystemExit(0 if report["pass"] else 1)


if __name__ == "__main__":
    main()
