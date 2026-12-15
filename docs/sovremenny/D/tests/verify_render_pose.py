#!/usr/bin/env python3
"""Real-WebGL SOV_D presentation-only launcher/director pose gate."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "docs/sovremenny/C"))
import verify_visual as visual_c  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("html", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    raw = args.html.read_bytes()
    errors: list[str] = []

    with sync_playwright() as playwright:
        browser = visual_c.launch(playwright, True)
        page = visual_c.open_scene(browser, raw, errors)
        page.evaluate(
            """async()=>{
              const v=__WIP148_3D_VIEW__;await v.open();v.c12ApplyPreset('LOW');
              v.focusPhysicalShipB('SHIP_SCENARIO_ENEMY_A');
            }"""
        )
        page.wait_for_function(
            "__WIP148_3D_VIEW__.navalShipPresentersB.has('SHIP_SCENARIO_ENEMY_A')",
            timeout=90_000,
        )
        result = page.evaluate(
            """()=>{
              const id='SHIP_SCENARIO_ENEMY_A',r=__AEGIS_ENGAGEMENT_RUNTIME__.ships.get(id),
                v=__WIP148_3D_VIEW__,p=v.navalShipPresentersB.get(id),s=r.weapons.executionD.sovM22D;
              const fore=s.launchers.find(q=>q.id==='MS196_FORE'),aft=s.launchers.find(q=>q.id==='MS196_AFT');
              Object.assign(fore,{bodyYawRad:.6,elevationRad:.25});
              Object.assign(aft,{bodyYawRad:Math.PI-.4,elevationRad:.30});
              const d1=s.directors.find(q=>q.id==='MR90_1'),d5=s.directors.find(q=>q.id==='MR90_5');
              Object.assign(d1,{bodyYawRad:-.35,elevationRad:.2});
              Object.assign(d5,{bodyYawRad:Math.PI+.3,elevationRad:.15});
              const snapshot={sovM22D:{
                launchers:s.launchers.map(q=>({nodeId:q.nodeId,restAzRad:q.restAzRad,bodyYawRad:q.bodyYawRad,elevationRad:q.elevationRad})),
                directors:s.directors.map(q=>({nodeId:q.nodeId,restAzRad:q.restAzRad,bodyYawRad:q.bodyYawRad,elevationRad:q.elevationRad}))
              }},before=JSON.stringify(__NAVAL_SIM_DIAG__.operationalImportMutationFingerprintV48Wip11B());
              p.syncShipFittings(snapshot);for(let i=0;i<3;i++)v.renderer.render(v.scene,v.camera);
              const after=JSON.stringify(__NAVAL_SIM_DIAG__.operationalImportMutationFingerprintV48Wip11B()),nodes=p._sovAssetA.nodes;
              const ids=['shtilf_yaw','shtilf_pitch','shtila_yaw','shtila_pitch',
                'orekh1_yaw','orekh2_yaw','orekh3_yaw','orekh4_yaw','orekh5_yaw','orekh6_yaw'];
              const rows=ids.map(id=>{const n=nodes.get(id),q=n?.quaternion;return {id,present:!!n,
                sourceAxis:n?.userData?.sourceAxis??null,quaternion:q?{x:q.x,y:q.y,z:q.z,w:q.w}:null,
                finite:!!q&&[q.x,q.y,q.z,q.w].every(Number.isFinite),angle:q?2*Math.acos(Math.max(-1,Math.min(1,q.w))):null};});
              const contract=p.contractAudit(),gl=v.renderer.getContext();gl.finish();
              return {rows,contract,readOnly:before===after,glError:gl.getError(),contextLost:gl.isContextLost(),
                simPose:{fore:{bodyYawRad:fore.bodyYawRad,elevationRad:fore.elevationRad},aft:{bodyYawRad:aft.bodyYawRad,elevationRad:aft.elevationRad},d1:d1.bodyYawRad,d5:d5.bodyYawRad},
                core:[...__CORE_SELFTEST_FAILURES__],faults:[__WIP125_DIAG__.wip150RuntimeFault(),__WIP125_DIAG__.wip150PresentationFault()]};
            }"""
        )
        page.screenshot(path=str(args.out / "sov-d-dynamic-pose.png"), full_page=True)
        browser.close()

    by_id = {row["id"]: row for row in result["rows"]}
    checks = {
        "pageErrors": not errors,
        "canonicalNodes": len(by_id) == 10 and all(row["present"] for row in by_id.values()),
        "sourceAxes": all(isinstance(row["sourceAxis"], list) and len(row["sourceAxis"]) == 3 for row in by_id.values()),
        "finite": all(row["finite"] for row in by_id.values()),
        "foreYawMoved": abs(by_id["shtilf_yaw"]["angle"] - .6) < 1e-6,
        "forePitchMoved": abs(by_id["shtilf_pitch"]["angle"] - .25) < 1e-6,
        "aftYawMoved": abs(by_id["shtila_yaw"]["angle"] - .4) < 1e-6,
        "aftPitchMoved": abs(by_id["shtila_pitch"]["angle"] - .30) < 1e-6,
        "directorYawMoved": abs(by_id["orekh1_yaw"]["angle"] - .35) < 1e-6 and abs(by_id["orekh5_yaw"]["angle"] - .30) < 1e-6,
        "readOnly": result["readOnly"],
        "contract": all((result["contract"].get("checks") or {}).values()),
        "glHealthy": result["glError"] == 0 and not result["contextLost"],
        "faultFree": not result["core"] and all(q is None for q in result["faults"]),
    }
    report = {"schema": "SOV_D_RENDER_DYNAMIC_POSE_1", "pass": all(checks.values()),
              "candidate": {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)},
              "checks": checks, "result": result, "errors": errors}
    (args.out / "dynamic-pose.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"pass": report["pass"], "checks": len(checks), "failed": [k for k,v in checks.items() if not v], "errors": errors}))
    raise SystemExit(0 if report["pass"] else 1)


if __name__ == "__main__":
    main()
