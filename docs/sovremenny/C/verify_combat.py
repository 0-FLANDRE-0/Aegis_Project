#!/usr/bin/env python3
"""Natural CG Harpoon -> MR-710 -> MR-123 -> AK-630 terminal gate.

The diagnostic is deliberately an observer, not a combat fixture.  It may place
and stop the two ships, select a naturally-created player track, and operate an
installed emitter through EMCON_B.  It never creates/inserts a track, sensor
measurement, fire solution, projectile hit, or terminal result.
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
RANGE_M = 12_000
TRACK_WAIT_TICKS = 4_800
TERMINAL_WAIT_TICKS = 9_000
SAMPLE_TICKS = 60


def strict(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def open_scene(browser, raw: bytes, errors: list[str]):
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
    page.goto("https://aegis.test/sov-c-combat?view3d=0", timeout=90_000)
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
    nested = value.get("ciws")
    return rows(nested, *names) if isinstance(nested, dict) else []


def side(row: dict[str, Any]) -> str | None:
    value = str(row.get("side", "")).upper()
    if value in {"PORT", "STARBOARD"}:
        return value
    text = " ".join(
        str(row.get(key, ""))
        for key in ("id", "equipmentId", "moduleName", "providerId")
    ).upper()
    if "PORT" in text or any(token in text for token in ("AK630_PF", "AK630_PA")):
        return "PORT"
    if "STARBOARD" in text or any(
        token in text for token in ("AK630_SF", "AK630_SA")
    ):
        return "STARBOARD"
    return None


def number(row: dict[str, Any], *keys: str) -> float | None:
    for key in keys:
        value = row.get(key)
        if isinstance(value, (int, float)) and math.isfinite(value):
            return float(value)
    return None


def total_counter(snapshot: Any, kind: str) -> float:
    if kind == "accepted":
        source = rows(snapshot, "directors", "providers", "mr123Directors")
        keys = (
            "measurementAccepted",
            "measurementsAccepted",
            "acceptedMeasurements",
            "accepted",
            "plotAccepted",
            "confirmations",
        )
    else:
        source = rows(snapshot, "mounts", "ak630Mounts")
        keys = ("shotCount", "roundsFired", "firedRounds", "shots")
    return sum(number(row, *keys) or 0 for row in source)


def mount_shots(snapshot: Any, wanted_side: str) -> float:
    mounts = rows(snapshot, "mounts", "ak630Mounts")
    count = sum(
        number(row, "shotCount", "roundsFired", "firedRounds", "shots") or 0
        for row in mounts
        if side(row) == wanted_side
    )
    if count:
        return count
    # An ammunition delta is an equally direct production-state observation.
    return sum(
        max(
            0,
            (number(row, "maxAmmo", "readyRounds") or number(row, "ammo") or 0)
            - (number(row, "ammo") or 0),
        )
        for row in mounts
        if side(row) == wanted_side
    )


def event_rows(snapshot: Any) -> list[dict[str, Any]]:
    return rows(snapshot, "events", "eventLog", "journal") + rows(
        snapshot, "terminalResults"
    )


def event_text(snapshot: Any) -> str:
    return json.dumps(event_rows(snapshot), ensure_ascii=False, sort_keys=True).upper()


def mr710_missile_tracks(sample: dict[str, Any]) -> list[dict[str, Any]]:
    sensor = sample.get("sovB") or {}
    result = []
    for row in sensor.get("tracks") or []:
        if not isinstance(row, dict):
            continue
        classification = str(row.get("classification", "")).upper()
        source = str(row.get("source", "")).upper()
        if (
            row.get("confirmed")
            and source.startswith("MR710")
            and classification in {"AIR", "ASM", "MISSILE", "AIR_MISSILE"}
        ):
            result.append(row)
    return result


def bounded_main_body_booster_picture(scene: dict[str, Any]) -> tuple[bool, bool, int]:
    """Return bounded, distinct-kinematics-seen, maximum simultaneous files.

    The Harpoon booster is a separate RF reflector after separation.  This is
    not a duplicate track: when two files coexist their measured motion must be
    observably different.  The check uses only MR-710 report DTOs.
    """
    maximum = 0
    distinct = False
    for sample in scene.get("samples") or []:
        tracks = mr710_missile_tracks(sample)
        maximum = max(maximum, len(tracks))
        if len(tracks) != 2:
            continue
        first, second = tracks
        if first.get("trackId") == second.get("trackId"):
            continue
        p1, p2 = first.get("positionM") or {}, second.get("positionM") or {}
        v1, v2 = first.get("velocityMps") or {}, second.get("velocityMps") or {}
        try:
            separation = math.sqrt(
                sum((float(p1.get(axis, 0)) - float(p2.get(axis, 0))) ** 2 for axis in ("x", "y", "z"))
            )
            velocity_delta = math.sqrt(
                sum((float(v1.get(axis, 0)) - float(v2.get(axis, 0))) ** 2 for axis in ("x", "y", "z"))
            )
        except (TypeError, ValueError):
            continue
        if separation > 50 and velocity_delta > 20:
            distinct = True
    return maximum <= 2, distinct, maximum


def journal_termination(sample: dict[str, Any]) -> dict[str, Any] | None:
    records = (sample.get("journal") or {}).get("records") or []
    for row in reversed(records):
        if isinstance(row, dict) and isinstance(row.get("termination"), dict):
            return row["termination"]
    return None


def explicit_ak630_terminal(snapshot: Any) -> bool:
    """Only a destructive AK-630 result is terminal.

    A projectile contact reported as DAMAGED is deliberately not terminal: the
    Harpoon must keep flying until the production journal records its actual
    miss/impact/retirement, or the gun records structural destruction.
    """
    for event in event_rows(snapshot):
        text = json.dumps(event, ensure_ascii=False, sort_keys=True).upper()
        if "AK630" not in text and "AK-630" not in text:
            continue
        if any(
            token in text
            for token in (
                "KILL",
                "STRUCT_FAIL",
                "INTERCEPT",
            )
        ):
            return True
    return False


def ak630_projectile_contact(snapshot: Any) -> bool:
    return any(
        (number(row, "hitCount", "hits") or 0) > 0
        for row in rows(snapshot, "mounts", "ak630Mounts")
    ) or any(
        "PROJECTILE_HIT" in json.dumps(event, ensure_ascii=False, sort_keys=True).upper()
        for event in event_rows(snapshot)
    )


def setup_scene(page, side_name: str, silence: str | None) -> dict[str, Any]:
    sign = 1 if side_name == "PORT" else -1
    return page.evaluate(
        """({id,sign,rangeM,silence})=>{
          const d=__NAVAL_SIM_DIAG__,own=__AEGIS_ACTIVE_SHIP_RUNTIME__,r=__AEGIS_ENGAGEMENT_RUNTIME__.ships.get(id),api=window.__SOV_C__;
          if(!r) return {ok:false,reason:'SOV_RUNTIME_MISSING'};
          if(!api||typeof api.snapshot!=='function') return {ok:false,reason:'SOV_C_SNAPSHOT_MISSING'};
          d.setEmcon(false);
          for(const ship of [own,r]){
            ship.dynamics.haltHorizontalContact();
            Object.assign(ship.navigation,{speed:0,targetSpeedKt:0,rudder:0,targetRudder:0,manualSpeedV15:true,manualRudderV15:true,vx:0,vy:0,worldPoseDtS:0});
          }
          own.navigation.positionWorld={x:0,y:0}; own.navigation.previousPositionWorld={x:0,y:0};
          own.navigation.heading=own.navigation.previousHeadingWorld=sign*Math.PI/2;
          r.navigation.positionWorld={x:0,y:sign*rangeM*.0038}; r.navigation.previousPositionWorld={...r.navigation.positionWorld};
          r.navigation.heading=r.navigation.previousHeadingWorld=0;
          let control=null;
          if(silence==='MR123') control=__EMCON_B__.command(id,{equipmentId:sign>0?'MR_123_VYMPEL_PORT':'MR_123_VYMPEL_STARBOARD',override:'FORCE_SILENT'},'DIAGNOSTIC');
          if(silence==='MR710') control=__EMCON_B__.command(id,{equipmentId:'MR_710_FREGAT_MA',override:'FORCE_SILENT'},'DIAGNOSTIC');
          d.stepTicks(120);
          const defense=d.defenseSnapshotE().ships.find(q=>q.entityId===id)??null;
          return {ok:true,sign,side:sign>0?'PORT':'STARBOARD',silence,control,defense,initial:api.snapshot(id),sovB:__SOV_B__.snapshot(id),truthFieldsExposed:api.snapshot(id)?.truthFieldsExposed};
        }""",
        {"id": SOV_ID, "sign": sign, "rangeM": RANGE_M, "silence": silence},
    )


def natural_target(page, sign: int) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    audit: list[dict[str, Any]] = []
    for elapsed in range(0, TRACK_WAIT_TICKS, SAMPLE_TICKS):
        row = page.evaluate(
            """({sign,rangeM,ticks})=>{
              const d=__NAVAL_SIM_DIAG__;d.stepTicks(ticks);
              const tracks=d.observerFacadeC(__AEGIS_ACTIVE_SHIP_RUNTIME__.entityId).tracks;
              const candidates=tracks.filter(q=>q.confirmed&&q.classification==='SURFACE'&&q.positionM&&Math.hypot(q.positionM.x,q.positionM.y-sign*rangeM)<1200)
                .sort((a,b)=>Math.hypot(a.positionM.x,a.positionM.y-sign*rangeM)-Math.hypot(b.positionM.x,b.positionM.y-sign*rangeM));
              return {elapsed:__WIP125_DIAG__.snapshot?.().simStepCounter??null,target:candidates[0]??null,count:tracks.length,sources:tracks.map(q=>q.source)};
            }""",
            {"sign": sign, "rangeM": RANGE_M, "ticks": SAMPLE_TICKS},
        )
        audit.append(row)
        if row.get("target"):
            return row["target"], audit
    return None, audit


def compact_sample(page, ticks: int) -> dict[str, Any]:
    return page.evaluate(
        """({id,ticks})=>{
          const d=__NAVAL_SIM_DIAG__,api=window.__SOV_C__;d.stepTicks(ticks);
          const r=__AEGIS_ENGAGEMENT_RUNTIME__.ships.get(id),c=api?.snapshot?.(id)??null,b=__SOV_B__.snapshot(id),j=__HARPOON_JOURNAL_F1__.snapshot();
          return {
            step:__WIP125_DIAG__.snapshot?.().simStepCounter??null,
            sovC:c?{schema:c.schema,truthFieldsExposed:c.truthFieldsExposed,ticks:c.ticks,directors:c.directors,mounts:c.mounts,projectileHits:c.projectileHits,terminalResults:c.terminalResults,events:(c.events??[]).slice(-32)}:null,
            sovB:{tracks:(b.tracks??[]).map(q=>({trackId:q.trackId,classification:q.classification,confirmed:q.confirmed,source:q.source,positionM:q.positionM,velocityMps:q.velocityMps})),stats:b.stats,decision:b.decision},
            journal:{schema:j.schema,records:(j.records??[]).map(q=>({launchAtS:q.launchAtS??q.atS??null,tubeId:q.tubeId??null,termination:q.termination??null}))},
            impacts:r?.weapons?.executionD?.impacts??[],
            defense:d.defenseSnapshotE().ships.find(q=>q.entityId===id)??null,
            core:[...__CORE_SELFTEST_FAILURES__],
            faults:[__WIP125_DIAG__.wip150RuntimeFault(),__WIP125_DIAG__.wip150PresentationFault()]
          };
        }""",
        {"id": SOV_ID, "ticks": ticks},
    )


def run_scenario(browser, raw: bytes, errors: list[str], name: str, side_name: str, silence: str | None) -> dict[str, Any]:
    page = open_scene(browser, raw, errors)
    setup = setup_scene(page, side_name, silence)
    if not setup.get("ok"):
        page.close()
        return {"name": name, "side": side_name, "silence": silence, "setup": setup, "samples": [], "trackAudit": []}
    target, track_audit = natural_target(page, int(setup["sign"]))
    if target:
        release = page.evaluate(
            """trackId=>{
              const d=__NAVAL_SIM_DIAG__,identity=d.a3SetOperatorIdentity(trackId,'HOSTILE'),gate=__HARPOON_DIAG_A__.gate(trackId);
              return {trackId,identity,gate,fire:gate.ok?__HARPOON_DIAG_A__.fire(trackId):{ok:false,reason:'GATE_REJECTED'}};
            }""",
            target["trackId"],
        )
    else:
        release = {"identity": None, "gate": {"ok": False, "reason": "NO_NATURAL_SURFACE_TRACK"}, "fire": {"ok": False, "reason": "NO_NATURAL_SURFACE_TRACK"}}

    samples: list[dict[str, Any]] = []
    if release["fire"].get("ok"):
        for _ in range(0, TERMINAL_WAIT_TICKS, SAMPLE_TICKS):
            sample = compact_sample(page, SAMPLE_TICKS)
            samples.append(sample)
            if journal_termination(sample) or explicit_ak630_terminal(sample.get("sovC")):
                # Keep one extra fixed sample so the terminal result is durable.
                samples.append(compact_sample(page, SAMPLE_TICKS))
                break
    final = samples[-1] if samples else compact_sample(page, 0)
    page.close()
    return {
        "name": name,
        "side": side_name,
        "silence": silence,
        "setup": setup,
        "target": target,
        "trackAudit": track_audit,
        "release": release,
        "samples": samples,
        "final": final,
    }


def timing(scene: dict[str, Any]) -> dict[str, int | None]:
    samples = scene.get("samples") or []
    initial = scene.get("setup", {}).get("initial") or {}
    base_accepted = total_counter(initial, "accepted")
    base_shots = total_counter(initial, "shots")
    result: dict[str, int | None] = {
        "mr710CueTick": None,
        "mr123AcceptedTick": None,
        "ak630ShotTick": None,
        "ak630HitTick": None,
        "terminalTick": None,
    }
    for index, sample in enumerate(samples, 1):
        tick = index * SAMPLE_TICKS
        sovc = sample.get("sovC") or {}
        text = event_text(sovc)
        if result["mr710CueTick"] is None and mr710_missile_tracks(sample):
            result["mr710CueTick"] = tick
        if result["mr123AcceptedTick"] is None and (
            total_counter(sovc, "accepted") > base_accepted
            or any(token in text for token in ("MEASUREMENT_ACCEPTED", "TRACK_CONFIRMED"))
        ):
            result["mr123AcceptedTick"] = tick
        if result["ak630ShotTick"] is None and (
            total_counter(sovc, "shots") > base_shots or "SHOT" in text or "MUZZLE" in text
        ):
            result["ak630ShotTick"] = tick
        if result["ak630HitTick"] is None and (
            any((number(row, "hitCount", "hits") or 0) > 0 for row in rows(sovc, "mounts", "ak630Mounts"))
            or any(token in text for token in ("PROJECTILE_HIT", "STRUCT_FAIL", "KILL"))
        ):
            result["ak630HitTick"] = tick
        if result["terminalTick"] is None and (
            journal_termination(sample) or explicit_ak630_terminal(sovc)
        ):
            result["terminalTick"] = tick
    return result


def deterministic_signature(scene: dict[str, Any]) -> dict[str, Any]:
    final = scene.get("final") or {}
    sovc = final.get("sovC") or {}
    mounts = []
    for row in rows(sovc, "mounts", "ak630Mounts"):
        mounts.append(
            {
                "id": row.get("id") or row.get("equipmentId"),
                "ammo": number(row, "ammo"),
                "shots": number(row, "shotCount", "roundsFired", "firedRounds", "shots"),
                "hits": number(row, "hitCount", "hits"),
                "state": row.get("state"),
                "hold": row.get("holdReason"),
            }
        )
    return {
        "target": scene.get("target"),
        "release": scene.get("release"),
        "timing": timing(scene),
        "mounts": mounts,
        "events": event_rows(sovc),
        "termination": journal_termination(final),
        "impacts": final.get("impacts") or [],
    }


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
        scenes = [
            run_scenario(browser, raw, errors, "port", "PORT", None),
            run_scenario(browser, raw, errors, "port-repeat", "PORT", None),
            run_scenario(browser, raw, errors, "starboard", "STARBOARD", None),
            run_scenario(browser, raw, errors, "mr123-silent", "PORT", "MR123"),
            run_scenario(browser, raw, errors, "mr710-silent", "PORT", "MR710"),
        ]
        browser.close()

    by_name = {scene["name"]: scene for scene in scenes}
    checks: dict[str, bool] = {"pageErrors": not errors}
    for scene in scenes:
        name = scene["name"]
        setup = scene.get("setup") or {}
        release = scene.get("release") or {}
        final = scene.get("final") or {}
        sovc = final.get("sovC") or {}
        all_sources = [
            str(source)
            for row in scene.get("trackAudit") or []
            for source in row.get("sources") or []
        ] + [
            str(row.get("source", ""))
            for sample in scene.get("samples") or []
            for row in (sample.get("sovB") or {}).get("tracks") or []
        ]
        checks[f"{name}.api"] = bool(setup.get("ok") and sovc)
        checks[f"{name}.naturalSurfaceTrack"] = bool(scene.get("target"))
        checks[f"{name}.realHarpoonRelease"] = bool(
            release.get("gate", {}).get("ok") and release.get("fire", {}).get("ok")
        )
        checks[f"{name}.noSyntheticSensorSource"] = not any(
            source.upper().startswith("TEST") for source in all_sources
        )
        checks[f"{name}.snapshotNoTruth"] = sovc.get("truthFieldsExposed") is False and not any(
            token in json.dumps(sovc, ensure_ascii=False)
            for token in ("truthRef", "_truthObject", "objectId")
        )
        checks[f"{name}.faultFree"] = all(
            not sample.get("core") and all(value is None for value in sample.get("faults") or [])
            for sample in scene.get("samples") or []
        )

    for name in ("port", "starboard"):
        scene = by_name[name]
        final = scene["final"]
        sovc = final.get("sovC") or {}
        t = timing(scene)
        correct = scene["side"]
        wrong = "STARBOARD" if correct == "PORT" else "PORT"
        checks[f"{name}.mr710NaturalCue"] = t["mr710CueTick"] is not None
        checks[f"{name}.mr123OwnMeasurement"] = t["mr123AcceptedTick"] is not None
        checks[f"{name}.correctSideFired"] = mount_shots(sovc, correct) > 0
        checks[f"{name}.oppositeSideDidNotFire"] = mount_shots(sovc, wrong) == 0
        checks[f"{name}.ak630ProjectileContact"] = ak630_projectile_contact(sovc)
        checks[f"{name}.terminalOutcomeRecorded"] = bool(
            journal_termination(final) or explicit_ak630_terminal(sovc)
        )
        checks[f"{name}.noSovImpact"] = not final.get("impacts")
        checks[f"{name}.terminalSequence"] = all(
            t[key] is not None
            for key in ("mr710CueTick", "mr123AcceptedTick", "ak630ShotTick", "ak630HitTick", "terminalTick")
        ) and t["mr710CueTick"] <= t["mr123AcceptedTick"] <= t["ak630ShotTick"] <= t["ak630HitTick"] <= t["terminalTick"]
        bounded_picture, distinct_booster, max_picture = bounded_main_body_booster_picture(scene)
        # The production Harpoon separates a physical RF-reflecting booster.
        # MR-710 may therefore hold one main-body and one booster AIR/ASM file;
        # more than two is unbounded track proliferation.
        checks[f"{name}.boundedMainBodyAndBoosterPicture"] = bounded_picture
        checks[f"{name}.mainBodyAndBoosterDistinctKinematics"] = (
            max_picture == 2 and distinct_booster
        )

    mr123 = by_name["mr123-silent"]
    mr123_final = mr123["final"].get("sovC") or {}
    mr123_t = timing(mr123)
    checks["mr123-silent.controlAccepted"] = bool(mr123["setup"].get("control", {}).get("ok"))
    checks["mr123-silent.mr710CuePreserved"] = mr123_t["mr710CueTick"] is not None
    checks["mr123-silent.noDirectorMeasurement"] = mr123_t["mr123AcceptedTick"] is None
    checks["mr123-silent.noAk630Fire"] = total_counter(mr123_final, "shots") == total_counter(mr123["setup"].get("initial") or {}, "shots")

    mr710 = by_name["mr710-silent"]
    mr710_final = mr710["final"].get("sovC") or {}
    mr710_t = timing(mr710)
    checks["mr710-silent.controlAccepted"] = bool(mr710["setup"].get("control", {}).get("ok"))
    checks["mr710-silent.noCue"] = mr710_t["mr710CueTick"] is None
    checks["mr710-silent.noDirectorMeasurement"] = mr710_t["mr123AcceptedTick"] is None
    checks["mr710-silent.noAk630Fire"] = total_counter(mr710_final, "shots") == total_counter(mr710["setup"].get("initial") or {}, "shots")

    checks["fixedSeedRepeatExact"] = (
        json.dumps(deterministic_signature(by_name["port"]), sort_keys=True, allow_nan=False)
        == json.dumps(deterministic_signature(by_name["port-repeat"]), sort_keys=True, allow_nan=False)
    )
    report = {
        "schema": "AEGIS_SOV_C_NATURAL_HARPOON_DEFENSE_GATE_1",
        "pass": all(checks.values()) and not errors,
        "candidate": {
            "file": args.html.name,
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        },
        "seed": SEED,
        "scenario": {
            "player": "CG_52_LATE_TICONDEROGA",
            "defender": "SOVREMENNY_956",
            "weapon": "RGM-84D_HARPOON",
            "rangeM": RANGE_M,
            "fixedTickHz": 60,
            "authority": "NATIVE_TRACK__NATIVE_HARPOON__NATIVE_MR710_MR123_AK630",
            "forbiddenInjectionUsed": False,
        },
        "checks": checks,
        "timings": {scene["name"]: timing(scene) for scene in scenes},
        "determinism": {
            "port": deterministic_signature(by_name["port"]),
            "repeat": deterministic_signature(by_name["port-repeat"]),
        },
        "scenes": scenes,
        "errors": errors,
    }
    (args.out / "combat.json").write_text(strict(report))
    print(
        json.dumps(
            {
                "pass": report["pass"],
                "checks": len(checks),
                "failed": [key for key, value in checks.items() if not value],
                "errors": errors,
            },
            ensure_ascii=False,
        ),
        flush=True,
    )
    raise SystemExit(0 if report["pass"] else 1)


if __name__ == "__main__":
    main()
