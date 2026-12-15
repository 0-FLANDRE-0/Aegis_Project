#!/usr/bin/env python3
"""SOV_C software-WebGL articulated-node and read-only renderer gate."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from playwright.sync_api import Browser, Page, sync_playwright


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "docs/helicopter/H"))
from browser import launch  # noqa: E402


SOV_ID = "SHIP_SCENARIO_ENEMY_A"
SEED = 1831565813
EXPECTED_NODES = (
    "fregat_yaw",
    "basstilt1_yaw",
    "basstilt1_pitch",
    "basstilt2_yaw",
    "basstilt2_pitch",
    "ak630pf_yaw",
    "ak630pf_pitch",
    "ak630sf_yaw",
    "ak630sf_pitch",
    "ak630pa_yaw",
    "ak630pa_pitch",
    "ak630sa_yaw",
    "ak630sa_pitch",
)


def strict(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def open_scene(browser: Browser, raw: bytes, errors: list[str]) -> Page:
    page = browser.new_page(viewport={"width": 1400, "height": 900})
    page.on("pageerror", lambda error: errors.append("PAGE: " + str(error)))
    page.on(
        "console",
        lambda message: errors.append("CONSOLE: " + message.text)
        if message.type == "error"
        else None,
    )
    page.add_init_script(f"window.__NAVAL_SIM_SEED__={SEED};")
    page.route(
        "https://aegis.test/**",
        lambda route: route.fulfill(body=raw, content_type="text/html"),
    )
    page.goto("https://aegis.test/sov-c-visual?view3d=1", timeout=90_000)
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
          __NAVAL_SIM_DIAG__.setTerrainDiagBypass(true);
          __NAVAL_SIM_DIAG__.wip13a3SetManualWeather({
            hsM:0,windSpeedMps:0,precipitation01:0
          });
          const r=__AEGIS_ENGAGEMENT_RUNTIME__.ships.get('SHIP_SCENARIO_ENEMY_A');
          r.dynamics.haltHorizontalContact();
          Object.assign(r.navigation,{speed:0,targetSpeedKt:0,vx:0,vy:0});
          __NAVAL_SIM_DIAG__.stepTicks(30);
        }"""
    )
    return page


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
        browser = launch(playwright, True)
        page = open_scene(browser, raw, errors)
        page.evaluate(
            """async()=>{
              const v=__WIP148_3D_VIEW__;
              await v.open();
              v.c12ApplyPreset('LOW');
              v.focusPhysicalShipB('SHIP_SCENARIO_ENEMY_A');
              Object.assign(v.orbit,{distance:210,targetY:12,yaw:-0.72,pitch:0.22});
            }"""
        )
        page.wait_for_function(
            "__WIP148_3D_VIEW__.navalShipPresentersB.has('SHIP_SCENARIO_ENEMY_A')",
            timeout=90_000,
        )
        page.evaluate("__WIP148_3D_VIEW__.render(performance.now())")
        page.wait_for_timeout(400)

        visual = page.evaluate(
            """expected=>{
              const v=__WIP148_3D_VIEW__;
              const presenter=v.navalShipPresentersB.get('SHIP_SCENARIO_ENEMY_A');
              const nodes=presenter?._sovAssetA?.nodes;
              const rows=expected.map(id=>{
                const node=nodes?.get(id),q=node?.quaternion;
                const quaternion=q?{x:q.x,y:q.y,z:q.z,w:q.w}:null;
                return {
                  id,present:!!node,visible:node?.visible??null,
                  quaternion,
                  quaternionFinite:!!q&&[q.x,q.y,q.z,q.w].every(Number.isFinite),
                  quaternionNorm:q?Math.hypot(q.x,q.y,q.z,q.w):null,
                  sourceAxis:Array.isArray(node?.userData?.sourceAxis)
                    ? [...node.userData.sourceAxis] : null
                };
              });
              const audit=v.physicalFleetAuditB();
              const root=audit.roots.find(row=>row.entityId==='SHIP_SCENARIO_ENEMY_A');
              const gl=v.renderer.getContext();
              return {
                rows,audit,root,
                renderer:{
                  contextLost:gl.isContextLost(),error:gl.getError(),
                  calls:v.renderer.info.render.calls,
                  triangles:v.renderer.info.render.triangles
                },
                shipPhysicsFeedback:presenter?.shipRoot?.userData?.physicsFeedback,
                publicContract:window.__SOV_C__?.contract?.()??null,
                core:[...(window.__CORE_SELFTEST_FAILURES__??[])],
                runtimeFault:window.__WIP125_DIAG__?.wip150RuntimeFault?.()??null,
                presentationFault:window.__WIP125_DIAG__?.wip150PresentationFault?.()??null
              };
            }""",
            list(EXPECTED_NODES),
        )
        records["visual"] = visual

        read_only = page.evaluate(
            """()=>{
              const d=__NAVAL_SIM_DIAG__,v=__WIP148_3D_VIEW__;
              const before=JSON.stringify(d.operationalImportMutationFingerprintV48Wip11B());
              for(let i=0;i<8;i++)v.renderer.render(v.scene,v.camera);
              const gl=v.renderer.getContext();gl.finish();
              return {
                same:before===JSON.stringify(d.operationalImportMutationFingerprintV48Wip11B()),
                glError:gl.getError(),contextLost:gl.isContextLost()
              };
            }"""
        )
        records["readOnly"] = read_only
        page.screenshot(path=str(args.out / "sov-c-webgl-pc.png"), full_page=True)

        rows = visual["rows"]
        root = visual.get("root") or {}
        contract = root.get("contract") or {}
        contract_checks = contract.get("checks") or {}
        checks["allExpectedNodesPresent"] = (
            len(rows) == len(EXPECTED_NODES)
            and {row["id"] for row in rows} == set(EXPECTED_NODES)
            and all(row["present"] for row in rows)
        )
        checks["allJointQuaternionsFinite"] = all(
            row["quaternionFinite"]
            and abs(float(row["quaternionNorm"]) - 1.0) < 1e-6
            for row in rows
        )
        checks["allSourceAxesRegistered"] = all(
            isinstance(row["sourceAxis"], list)
            and len(row["sourceAxis"]) == 3
            and all(isinstance(value, (int, float)) for value in row["sourceAxis"])
            for row in rows
        )
        checks["rendererPhysicsFeedbackFalse"] = (
            visual["shipPhysicsFeedback"] is False
            and contract_checks.get("ciwsPresentationOnly") is True
            and (visual.get("publicContract") or {}).get("rendererFeedback") is False
        )
        checks["rendererContractPass"] = (
            contract.get("pass") is True
            and contract.get("sourceTriangles") == 48_925
            and contract_checks.get("activeJointPoseFinite") is True
            and contract_checks.get("nonSensorNodesParked") is True
        )
        renderer = visual["renderer"]
        checks["actualWebGlHealthy"] = (
            not renderer["contextLost"]
            and renderer["error"] == 0
            and renderer["calls"] > 0
            and renderer["triangles"] > 0
        )
        checks["renderReadOnlyFingerprint"] = (
            read_only["same"]
            and read_only["glError"] == 0
            and not read_only["contextLost"]
        )
        checks["noPageConsoleOrCoreErrors"] = (
            not errors
            and not visual["core"]
            and not visual["runtimeFault"]
            and not visual["presentationFault"]
        )
        page.close()
        browser.close()

    report = {
        "schema": "AEGIS_SOV_C_VISUAL_GATE_1",
        "pass": all(checks.values()),
        "checks": checks,
        "records": records,
        "errors": errors,
        "expectedNodes": list(EXPECTED_NODES),
        "htmlSha256": hashlib.sha256(raw).hexdigest(),
        "screenshot": "sov-c-webgl-pc.png",
        "limits": (
            "SwiftShader software WebGL verifies the source hierarchy, articulated "
            "joint transforms, GL health and renderer read-only contract; it is not a "
            "physical-phone GPU benchmark."
        ),
    }
    (args.out / "visual.json").write_text(strict(report), encoding="utf-8")
    print(
        json.dumps(
            {
                "pass": report["pass"],
                "checks": len(checks),
                "failed": [key for key, value in checks.items() if not value],
                "errors": errors,
                "screenshot": str(args.out / "sov-c-webgl-pc.png"),
            },
            ensure_ascii=False,
        )
    )
    raise SystemExit(0 if report["pass"] else 1)


if __name__ == "__main__":
    main()
