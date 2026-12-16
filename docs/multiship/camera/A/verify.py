#!/usr/bin/env python3
"""Browser contract for the presentation-only enemy-ship camera control."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from playwright.sync_api import Page, sync_playwright


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "docs" / "multiship" / "G"))
from browser_g import launch, load_fleet  # noqa: E402


ENEMY_ID = "SHIP_SCENARIO_ENEMY_A"
ALLY_ID = "SHIP_SCENARIO_ALLY_F"


def strict(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2,
                      allow_nan=False, sort_keys=True) + "\n"


def operational(page: Page) -> str:
    return page.evaluate("""()=>JSON.stringify(
      __NAVAL_SIM_DIAG__.exportOperationalStateV48Wip11A(),
      (key,value)=>key==='performance'?undefined:value)""")


def press(page: Page, selector: str, touch: bool) -> None:
    locator = page.locator(selector)
    locator.tap() if touch else locator.click()


def open_camera_controls(page: Page, touch: bool) -> None:
    # The default NAV/ARM preset may cover the left control rail at some test
    # viewports. Close those normal movable windows through their public UI API;
    # the category/button clicks below remain real pointer/touch input.
    page.evaluate("""()=>{for(const id of ['NAV','ARM','FLEET','AIR','SYS','INFO','LOCKED','CIC'])
      window.__UI_A__?.close?.(id);}""")
    if page.locator("#c14ControlsToggle").get_attribute("aria-expanded") != "true":
        press(page, "#c14ControlsToggle", touch)
    if page.locator("#c15CameraCategory").get_attribute("aria-expanded") != "true":
        press(page, "#c15CameraCategory", touch)
    page.locator("#c15CameraFlyout").wait_for(state="visible")


def focus_snapshot(page: Page) -> dict[str, Any]:
    return page.evaluate("""()=>{
      const v=__WIP148_3D_VIEW__,focused=__AEGIS_ENGAGEMENT_RUNTIME__.ships.get(v.navalFocusB)??null;
      const button=id=>{const b=document.getElementById(id);return b?{text:b.textContent.trim(),pressed:b.getAttribute('aria-pressed'),active:b.classList.contains('active')}:null;};
      return {focus:v.navalFocusB,role:focused?.role??null,ally:button('external3DNavalShipBtn'),enemy:button('external3DEnemyShipBtn'),
        competing:{helo:v.heloFocusA??null,surface:!!v.surfaceFocus.enabled,surfaceKey:v.surfaceFocus.key??null,follow:!!v.follow.enabled,model:!!v._c5Focus,pan:{...(v.c14CameraPan??{})}}};
    }""")


def present_case(browser, body: bytes, width: int, height: int,
                 touch: bool, out: Path) -> dict[str, Any]:
    errors: list[str] = []
    page = load_fleet(browser, body, own="DDG_119_LATE_FLIGHT_IIA",
                      ally="CG_52_LATE_TICONDEROGA", enemy="SOVREMENNY_956",
                      width=width, height=height, webgl=True, errors=errors,
                      touch=touch)
    page.wait_for_function("""ids=>{const v=window.__WIP148_3D_VIEW__;
      return v?.ready&&ids.every(id=>v.navalShipPresentersB.has(id));}""",
                           arg=[ALLY_ID, ENEMY_ID], timeout=120_000)
    page.evaluate("__WIP148_3D_VIEW__.c12ApplyPreset('LOW')")
    page.evaluate("""()=>{for(const id of ['NAV','ARM','FLEET','AIR','SYS','INFO','LOCKED','CIC'])
      window.__UI_A__?.close?.(id);}""")
    before = operational(page)
    press(page, "#external3DNavalShipBtn", touch)
    page.wait_for_function(f"__WIP148_3D_VIEW__.navalFocusB==='{ALLY_ID}'")
    ally_state = focus_snapshot(page)
    page.wait_for_timeout(280)
    press(page, "#external3DNavalShipBtn", touch)
    page.wait_for_function("__WIP148_3D_VIEW__.navalFocusB===null")
    initial = focus_snapshot(page)
    open_camera_controls(page, touch)
    enemy = page.locator("#external3DEnemyShipBtn")
    ally = page.locator("#external3DNavalShipBtn")
    enemy_box = enemy.bounding_box()
    grid_box = page.locator("#c15CameraFlyout .c14-button-grid").bounding_box()
    checks: dict[str, bool] = {
        "enemyButtonUnique": enemy.count() == 1,
        "friendlyButtonUnique": ally.count() == 1,
        "enemyButtonInCameraFlyout": page.evaluate("""()=>{
          const grid=document.querySelector('#c15CameraFlyout .c14-button-grid');
          return document.getElementById('external3DEnemyShipBtn')?.parentElement===grid;
        }"""),
        "friendlyButtonRetainedInTopbar": page.evaluate("""()=>{
          const button=document.getElementById('external3DNavalShipBtn');
          return !!button?.closest('.external3d-toolbar')&&!button.closest('#c14ControlsDrawer');
        }"""),
        "enemyButtonInsideViewport": bool(enemy_box and 0 <= enemy_box["x"] and
                                           enemy_box["x"] + enemy_box["width"] <= width and
                                           0 <= enemy_box["y"] and
                                           enemy_box["y"] + enemy_box["height"] <= height),
        "enemyButtonInsideFlyoutGrid": bool(enemy_box and grid_box and
                                             enemy_box["x"] >= grid_box["x"] - 1 and
                                             enemy_box["y"] >= grid_box["y"] - 1 and
                                             enemy_box["x"] + enemy_box["width"] <= grid_box["x"] + grid_box["width"] + 1 and
                                             enemy_box["y"] + enemy_box["height"] <= grid_box["y"] + grid_box["height"] + 1),
    }

    checks.update({
        "friendlyButtonStillWorks": ally_state["focus"] == ALLY_ID and
                                    ally_state["role"] == "ALLY",
        "friendlyRoleStateExclusive": ally_state["ally"]["pressed"] == "true" and
                                      ally_state["enemy"]["pressed"] == "false",
        "friendlyButtonReturnsOwnship": initial["focus"] is None,
        "initialButtonsUnpressed": initial["ally"]["pressed"] == "false" and
                                   initial["enemy"]["pressed"] == "false",
    })

    page.evaluate("""()=>{const v=__WIP148_3D_VIEW__;
      v.heloFocusA='TEST_HELO';v.surfaceFocus.enabled=true;v.surfaceFocus.key='TEST_HULK';
      v.follow.enabled=true;v.follow.key='TEST_MISSILE';v._c5Focus={local:new v.THREE.Vector3()};
      v.c14CameraPan={x:.2,y:-.15};}""")
    press(page, "#external3DEnemyShipBtn", touch)
    page.wait_for_function(f"__WIP148_3D_VIEW__.navalFocusB==='{ENEMY_ID}'")
    page.wait_for_function("""id=>{const v=__WIP148_3D_VIEW__,p=v.navalShipPresentersB.get(id);
      if(!p)return false;const q=p.shipRoot.getWorldPosition(new v.THREE.Vector3());
      return v.camera.position.distanceTo(q)<310;}""", arg=ENEMY_ID,
                           timeout=90_000)
    focused = page.evaluate("""id=>{const v=__WIP148_3D_VIEW__,p=v.navalShipPresentersB.get(id),
      q=p.shipRoot.getWorldPosition(new v.THREE.Vector3());return {
        state:(()=>{const focused=__AEGIS_ENGAGEMENT_RUNTIME__.ships.get(v.navalFocusB)??null,a=document.getElementById('external3DNavalShipBtn'),e=document.getElementById('external3DEnemyShipBtn');return {focus:v.navalFocusB,role:focused?.role??null,ally:{text:a.textContent.trim(),pressed:a.getAttribute('aria-pressed'),active:a.classList.contains('active')},enemy:{text:e.textContent.trim(),pressed:e.getAttribute('aria-pressed'),active:e.classList.contains('active')},competing:{helo:v.heloFocusA??null,surface:v.surfaceFocus.enabled,surfaceKey:v.surfaceFocus.key??null,follow:v.follow.enabled,model:!!v._c5Focus,pan:{...v.c14CameraPan}}};})(),
        distance:v.camera.position.distanceTo(q),camera:v.camera.position.toArray(),target:q.toArray()};}""", ENEMY_ID)
    state = focused["state"]
    checks.update({
        "focusUsesPhysicalEnemyRuntime": state["focus"] == ENEMY_ID and state["role"] == "ENEMY",
        "cameraTracksEnemyPresenter": focused["distance"] < 310,
        "enemyRoleStateExclusive": state["enemy"]["pressed"] == "true" and
                                   state["enemy"]["active"] and
                                   state["ally"]["pressed"] == "false" and
                                   not state["ally"]["active"],
        "focusedButtonOffersOwnship": state["enemy"]["text"] == "내 함선 보기",
        "competingCameraModesCleared": state["competing"] == {
            "helo": None, "surface": False, "surfaceKey": None,
            "follow": False, "model": False, "pan": {"x": 0, "y": 0}},
    })
    page.screenshot(path=str(out / f"enemy-focused-{width}x{height}.png"))

    page.wait_for_timeout(280)
    press(page, "#external3DEnemyShipBtn", touch)
    page.wait_for_function("__WIP148_3D_VIEW__.navalFocusB===null")
    returned = focus_snapshot(page)
    checks.update({
        "enemyButtonReturnsToOwnship": returned["focus"] is None,
        "enemyButtonRestoresLabel": returned["enemy"]["text"] == "적함 보기" and
                                    returned["enemy"]["pressed"] == "false",
    })
    page.wait_for_timeout(280)
    press(page, "#external3DEnemyShipBtn", touch)
    page.wait_for_function(f"__WIP148_3D_VIEW__.navalFocusB==='{ENEMY_ID}'")
    page.evaluate("__WIP148_3D_VIEW__.resetCamera()")
    reset = focus_snapshot(page)
    checks.update({
        "resetCameraReturnsOwnship": reset["focus"] is None,
        "resetCameraResyncsButtons": reset["enemy"]["text"] == "적함 보기" and
                                     reset["enemy"]["pressed"] == "false" and
                                     reset["ally"]["pressed"] == "false",
        "cameraControlsReadOnly": before == operational(page),
        "coreAndRuntimeFaultsZero": page.evaluate("""()=>__CORE_SELFTEST_FAILURES__.length===0&&
          !__WIP125_DIAG__.wip150RuntimeFault()&&!__WIP125_DIAG__.wip150PresentationFault()"""),
        "pageErrorsZero": not errors,
    })
    page.close()
    return {"viewport": [width, height], "input": "touch" if touch else "pointer",
            "checks": checks, "allyState": ally_state, "initial": initial, "focused": focused,
            "returned": returned, "reset": reset, "errors": errors}


def absent_case(browser, body: bytes, out: Path) -> dict[str, Any]:
    errors: list[str] = []
    page = load_fleet(browser, body, own="DDG_119_LATE_FLIGHT_IIA",
                      ally="NONE", enemy="NONE", width=832, height=384,
                      webgl=True, errors=errors, touch=True)
    page.wait_for_function("window.__WIP148_3D_VIEW__?.ready", timeout=120_000)
    page.evaluate("__WIP148_3D_VIEW__.c12ApplyPreset('LOW')")
    open_camera_controls(page, True)
    before = operational(page)
    button = page.locator("#external3DEnemyShipBtn")
    press(page, "#external3DEnemyShipBtn", True)
    page.wait_for_timeout(150)
    state = focus_snapshot(page)
    checks = {
        "buttonRemainsDiscoverable": button.count() == 1 and button.inner_text().strip() == "적함 보기",
        "missingEnemyDoesNotChangeFocus": state["focus"] is None,
        "missingEnemyDoesNotPressButton": state["enemy"]["pressed"] == "false",
        "missingEnemyReadOnly": before == operational(page),
        "coreAndRuntimeFaultsZero": page.evaluate("""()=>__CORE_SELFTEST_FAILURES__.length===0&&
          !__WIP125_DIAG__.wip150RuntimeFault()&&!__WIP125_DIAG__.wip150PresentationFault()"""),
        "pageErrorsZero": not errors,
    }
    page.screenshot(path=str(out / "enemy-absent-832x384.png"))
    page.close()
    return {"viewport": [832, 384], "input": "touch", "checks": checks,
            "state": state, "errors": errors}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("--out", type=Path, default=HERE / "results")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    body = args.html.read_bytes()
    with sync_playwright() as playwright:
        browser = launch(playwright, True)
        cases = [
            present_case(browser, body, 1100, 800, False, args.out),
            present_case(browser, body, 832, 384, True, args.out),
            absent_case(browser, body, args.out),
        ]
        browser.close()
    report = {
        "schema": "AEGIS_ENEMY_CAMERA_A_BROWSER_CONTRACT_1",
        "product": args.html.name,
        "sha256": hashlib.sha256(body).hexdigest(),
        "cases": cases,
        "checks": {"allCasesPass": all(all(case["checks"].values()) for case in cases)},
    }
    report["pass"] = all(report["checks"].values())
    (args.out / "ENEMY_CAMERA_RESULTS.json").write_text(strict(report), encoding="utf-8")
    print(strict(report), end="")
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
