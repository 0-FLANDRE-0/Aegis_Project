#!/usr/bin/env python3
"""Focused SOV_D 9M38 terminal-ordnance and fuze-safety contract gate.

This test never modifies the product.  It executes the exact packed helper
functions for the arming boundary truth table, then uses the product's
browser diagnostic facade to exercise the dedicated WIP12B M22 terminal
profile and to re-run the inherited WIP12B baseline diagnostic.
"""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "docs/bunkerhill/K"))
from browser_i import launch  # noqa: E402


PACKED = re.compile(rb'(data-c55-index="13">)([^<]+)')
BASELINE_WIP12B_CHECKS = (
    "fiveLiveOrdnance",
    "massSeparated",
    "dualFuzeInterceptors",
    "essmAssumptionExplicit",
    "contactResolvesBoundaryFirst",
    "proximityBeforeBoundary",
    "dudHasNoWarheadEffect",
    "asmExactCompatNoRng",
    "damagePacketIdentity",
    "fireControlDeferred",
    "boundedTransientLedger",
)


def strict(value: object) -> str:
    return json.dumps(
        value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False
    ) + "\n"


def unpack(raw: bytes) -> str:
    rows = list(PACKED.finditer(raw))
    if len(rows) != 1:
        raise AssertionError(f"packed-main-count:{len(rows)}")
    return gzip.decompress(
        base64.b64decode(rows[0].group(2), validate=True)
    ).decode("utf-8")


def function_row(source: str, name: str) -> str:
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
                    rows.append(source[match.start(): index + 1])
                    break
    if len(rows) != 1:
        raise AssertionError(f"function-count:{name}:{len(rows)}")
    return rows[0]


def arming_truth_table(source: str) -> dict[str, Any]:
    arming = re.search(
        r"arming:\{enabled:true,minFlightTimeS:([0-9.]+),minTravelM:([0-9.]+)\}",
        source,
    )
    if not arming:
        raise AssertionError("m22-arming-profile-not-found")
    min_time, min_travel = map(float, arming.groups())
    snippets = "\n".join((
        function_row(source, "sovDIsM22MissileD"),
        function_row(source, "sovDFuzeSafetyReadyD"),
        function_row(source, "sovDProximityFuzeArmingReadyD"),
    ))
    script = f"""
const SOV_D_M22_COMMON_IDS_D={{missile:'9M38_URAGAN_EARLY_SIM',warhead:'M22_9M38'}};
{snippets}
const p={{arming:{{enabled:true,minFlightTimeS:{min_time},minTravelM:{min_travel}}}}};
const row=(name,life,travel,rangeKm)=>{{
  const m={{_v1Profile:{{id:SOV_D_M22_COMMON_IDS_D.missile}},life,_m22TravelM_D:travel}};
  return {{name,life,travel,rangeKm,safety:sovDFuzeSafetyReadyD(m,p),
    proximity:sovDProximityFuzeArmingReadyD(m,p,rangeKm,1.8)}};
}};
const rows=[
 row('before-time',{min_time}-0.001,{min_travel},1.0),
 row('before-travel',{min_time},{min_travel}-0.001,1.0),
 row('exact-safety-boundary',{min_time},{min_travel},1.0),
 row('inside-range',{min_time},{min_travel},1.799),
 row('at-range-boundary',{min_time},{min_travel},1.8)
];
const nonM22={{_v1Profile:{{id:'SM2MR_BLKIIIA_SIM'}},life:0,_m22TravelM_D:0}};
process.stdout.write(JSON.stringify({{rows,
  disabled:sovDFuzeSafetyReadyD({{_v1Profile:{{id:SOV_D_M22_COMMON_IDS_D.missile}},life:0,_m22TravelM_D:0}},{{arming:{{enabled:false}}}}),
  nonM22:sovDFuzeSafetyReadyD(nonM22,p)}}));
"""
    completed = subprocess.run(
        ["node"], input=script, text=True, capture_output=True, check=True
    )
    result = json.loads(completed.stdout)
    result["profile"] = {"minFlightTimeS": min_time, "minTravelM": min_travel}
    result["packedCallSites"] = {
        "proximitySafetyHelper": source.count("sovDProximityFuzeArmingReadyD("),
        "contactSafetyHelper": source.count(
            "sovDIsM22MissileD(m)?sovDFuzeSafetyReadyD(m)"
        ),
        "travelAccumulator": source.count(
            "sovDAccumulateFlightDistanceD(m,_m22PreviousD)"
        ),
    }
    return result


def browser_terminal(raw: bytes) -> dict[str, Any]:
    errors: list[dict[str, str]] = []
    with sync_playwright() as playwright:
        browser = launch(playwright, False)
        page = browser.new_page(viewport={"width": 1000, "height": 760})
        page.set_default_timeout(180_000)
        page.on("pageerror", lambda error: errors.append(
            {"kind": "pageerror", "message": str(error)}
        ))
        page.on("console", lambda message: errors.append(
            {"kind": "console.error", "message": message.text}
        ) if message.type == "error" and "favicon" not in message.text.lower() else None)
        page.add_init_script("window.__NAVAL_SIM_SEED__=1831565813;")
        page.route(
            "https://aegis.test/**",
            lambda route: route.fulfill(body=raw, content_type="text/html"),
        )
        page.goto(
            "https://aegis.test/sov-d-terminal-safety?view3d=0",
            wait_until="load", timeout=90_000,
        )
        page.wait_for_selector("#aegisShipConfirmBtn", timeout=90_000)
        deployment = page.locator("[data-deployment-a]:visible")
        deployment.locator("[data-ally-choice]").select_option(
            "DDG_119_LATE_FLIGHT_IIA"
        )
        deployment.locator("[data-enemy-choice]").select_option("SOVREMENNY_956")
        deployment.locator("[data-target-choice]").select_option("NONE")
        deployment.locator("[data-enemy-aircraft-choice]").select_option("OFF")
        page.locator("#aegisShipSelect").select_option("CG_52_LATE_TICONDEROGA")
        page.locator("#aegisShipConfirmBtn").click()
        page.wait_for_function(
            "window.C55Packaging?.ready&&window.__WIP125_DIAG__&&window.__SOV_D__",
            timeout=120_000,
        )
        result = page.evaluate(
            """()=>{
              document.getElementById('wip125DepartBtn').click();
              __NAVAL_SIM_DIAG__.ciwsB1Closure.setPaused(true);
              const d=__NAVAL_SIM_DIAG__,diag=d.wip12bTerminalDiagnostics(),
                live=d.wip12bLiveOrdnance(),
                contact=d.wip12bResolveSurfaceTerminal({weaponKey:'M22_9M38',
                  fuzePath:'CONTACT_DIRECT_ACTION',impactEventId:'SOV_D_M22_CONTACT'}),
                proximity=d.wip12bResolveSurfaceTerminal({weaponKey:'9M38',
                  fuzePath:'PROXIMITY',impactEventId:'SOV_D_M22_PROX',
                  detonationPoint:{x:-.45,y:0,z:0}}),
                dud=d.wip12bResolveSurfaceTerminal({weaponKey:'M22',
                  fuzePath:'DUD',impactEventId:'SOV_D_M22_DUD'}),
                record=d.wip12bRecordInterceptorTerminalEffect({id:'M22_TEST',
                  _fuzeTriggerReason:'proximity',vx:0.2,vy:0,vz:0,x:0,y:0,z:100,
                  _interceptWarheadKeyD:'M22_9M38'},'M22_9M38',{id:'TARGET'},'KILL');
              const summary=q=>({weaponKey:q.weaponKey,fuzePath:q.fuzePath,
                integrationMode:q.integrationMode,bodyMassKg:q.spec?.body?.massKg,
                fragmentModelId:q.spec?.payload?.fragmentModelId,
                terminationReason:q.trace?.terminationReason,
                blastCount:q.damagePacket?.blast?.length??0,
                fragmentCount:q.damagePacket?.warheadFragments?.length??0,
                detonated:q.trace?.finalState?.fuze?.detonated??null});
              return {diag,keys:Object.keys(live).sort(),m22:live.M22_9M38,
                contact:summary(contact),proximity:summary(proximity),dud:summary(dud),
                record:{weaponKey:record?.weaponKey,fuzePath:record?.fuzePath,
                  sourceProjectileId:record?.sourceProjectileId,
                  fragmentModelId:record?.trace?.damagePacket?.warheadFragments?.[0]?.fragmentModelId,
                  bodyMassKg:record?.trace?.startState?.massKg},
                core:[...__CORE_SELFTEST_FAILURES__],
                faults:[__WIP125_DIAG__.wip150RuntimeFault(),
                  __WIP125_DIAG__.wip150PresentationFault()]};
            }"""
        )
        browser.close()
    result["pageErrors"] = errors
    return result


def run(html: Path) -> dict[str, Any]:
    raw = html.read_bytes()
    source = unpack(raw)
    arming = arming_truth_table(source)
    browser = browser_terminal(raw)
    rows = {row["name"]: row for row in arming["rows"]}
    diag_checks = browser["diag"]["checks"]
    checks = {
        "armingBlocksBeforeMinimumTime": not rows["before-time"]["safety"],
        "armingBlocksBeforeMinimumTravel": not rows["before-travel"]["safety"],
        "armingAllowsExactTimeAndTravelBoundary": rows["exact-safety-boundary"]["safety"],
        "proximityRequiresInsideArmingRange": (
            rows["inside-range"]["proximity"]
            and not rows["at-range-boundary"]["proximity"]
        ),
        "disabledArmingAndLegacyMissileUnaffected": arming["disabled"] and arming["nonM22"],
        "liveProximityContactAndTravelCallSitesPresent": (
            arming["packedCallSites"]["proximitySafetyHelper"] == 3
            and arming["packedCallSites"]["contactSafetyHelper"] == 2
            and arming["packedCallSites"]["travelAccumulator"] == 2
        ),
        "baselineWip12bDiagnosticsStillPass": (
            browser["diag"]["pass"]
            and all(diag_checks.get(name) is True for name in BASELINE_WIP12B_CHECKS)
        ),
        "dedicatedM22DiagnosticPasses": diag_checks.get("m22DedicatedTerminal") is True,
        "dedicatedM22ProfileRegistered": (
            browser["m22"]["id"] == "M22_9M38"
            and browser["m22"]["spec"]["body"]["massKg"] == 685
            and browser["m22"]["spec"]["payload"]["fragmentModelId"]
            == "M22_9M38_FOCUSED"
        ),
        "m22TerminalPathsUseDedicatedProfile": all(
            browser[name]["weaponKey"] == "M22_9M38"
            and browser[name]["bodyMassKg"] == 685
            and browser[name]["fragmentModelId"] == "M22_9M38_FOCUSED"
            for name in ("contact", "proximity", "dud")
        ),
        "m22DudHasNoWarheadEffect": (
            browser["dud"]["blastCount"] == 0
            and browser["dud"]["fragmentCount"] == 0
            and browser["dud"]["detonated"] is False
        ),
        "interceptorRecordUsesM22FragmentKey": (
            browser["record"]["weaponKey"] == "M22_9M38"
            and browser["record"]["sourceProjectileId"] == "M22_9M38"
            and browser["record"]["fragmentModelId"] == "M22_9M38_FOCUSED"
            and browser["record"]["bodyMassKg"] == 685
        ),
        "pageCoreAndRuntimeFaultFree": (
            not browser["pageErrors"]
            and not browser["core"]
            and all(value is None for value in browser["faults"])
        ),
    }
    return {
        "schema": "AEGIS_SOV_D_TERMINAL_SAFETY_CONTRACT_1",
        "status": "PASS" if all(checks.values()) else "FAIL",
        "pass": all(checks.values()),
        "candidate": {
            "path": str(html.resolve()), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        },
        "checks": checks,
        "evidence": {"arming": arming, "browser": browser},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "html", nargs="?", type=Path,
        default=ROOT / "Aegis_SIM_v48_WIP_SOV_D.html",
    )
    parser.add_argument("--json", dest="json_output", type=Path)
    args = parser.parse_args()
    if not args.html.is_file():
        parser.error(f"candidate HTML does not exist: {args.html}")
    report = run(args.html)
    payload = strict(report)
    if args.json_output:
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(payload, encoding="utf-8")
    print(payload, end="")
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
