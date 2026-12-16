#!/usr/bin/env python3
"""Natural M-22 interception followed through the player track's MEM lifetime.

This wraps the accepted SOV_D natural-combat gate.  It does not inject a
measurement, track, intercept or terminal result.  Once the native Harpoon
record reports a terminal outcome, the wrapper only advances fixed ticks and
reads the player's anonymous track files for twenty additional seconds.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[5]
NATURAL = ROOT / "docs/sovremenny/D/tests/verify_natural_m22.py"
POST_TERMINAL_TICKS = 20 * 60
SAMPLE_TICKS = 30


def load_natural():
    spec = importlib.util.spec_from_file_location("sov_d_natural_m22", NATURAL)
    if spec is None or spec.loader is None:
        raise RuntimeError("NATURAL_M22_IMPORT_FAILED")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def strict(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2,
                      allow_nan=False, sort_keys=True) + "\n"


def player_track_snapshot(page: Any, ticks: int) -> dict[str, Any]:
    return page.evaluate(
        """ticks=>{
          const d=__NAVAL_SIM_DIAG__;d.stepTicks(ticks);
          const own=__AEGIS_ACTIVE_SHIP_RUNTIME__,manager=own.combatSystem.trackManager;
          const fingerprint=d.operationalImportMutationFingerprintV48Wip11B(),
            launchRecords=(fingerprint.world?.harpoonLaunchRecords??[]).map(r=>({
              id:r.id,releaseStep:r.releaseStep,claimedTrackId:r.claimedTrackId??null,
              lastRadarSampleG:r.lastRadarSampleG?{...r.lastRadarSampleG}:null}));
          const weapons=d.weaponsSnapshotD(),physicalM22=(weapons.ships.find(q=>
            q.entityId==='SHIP_SCENARIO_ENEMY_A')?.sam??[]).map(q=>({id:q.id,
              trackKey:q.trackKey,lifeS:q.lifeS,xWorld:q.x,yWorld:q.y,zM:q.z,
              dead:!!q.dead,deathReason:q.deathReason??null}));
          const rows=[...manager.tracks.values()].filter(q=>q&&q.sensorDetected!==false)
            .map(q=>({trackId:q.trackId,trackNumber:q.trackNumber??null,
              classification:q.classification??'UNKNOWN',domain:q.domain??'UNKNOWN',
              confirmed:!!q.confirmed,isASM:!!q.isASM,ownHarpoon:!!q._harpoonOwnC,
              ownHarpoonCorrelation:q._harpoonOwnC?{...q._harpoonOwnC}:null,
              source:q.sensorSource??null,sensorAgeS:Number(q.sensorAge??0),
              ttlS:Number(q.ttl??0),memActive:!!q.memActive,
              reacquiring:!!q.reacquiring,lifecycle:q.trackLifecycle??null,
              memoryReason:q._memReason??null,
              engagementAuthority:q.engagementAuthority??null,
              authorityReason:q._a3AuthorityReason??null,
              trackUid:q.trackUid??null,xWorld:Number(q.x),yWorld:Number(q.y),
              zM:Number(q.z??0),vxWorldS:Number(q.vx??0),vyWorldS:Number(q.vy??0),
              vzMps:Number(q.vz??0),lastMeasurementStep:q._lastMeasurementStep??null,
              posSigmaM:Math.sqrt(Math.max(0,Number(q._kfP?.[0]??0),
                Number(q._kfP?.[7]??0),Number(q._kfP?.[14]??0)))}));
          const ownDefense=d.defenseSnapshotE().ships.find(q=>q.entityId===own.entityId);
          return {step:Math.round((d.observerSnapshotC().worldTimeS??0)*60),
            rows,launchRecords,postRunTruthDiagnosticOnly:{physicalM22},
            ownDefense:ownDefense?{mode:ownDefense.mode??null,
              recentInterceptEvents:(ownDefense.control?.recentInterceptEvents??[]).length}:null};
        }""",
        ticks,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("html", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--repeat", action="store_true")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    natural = load_natural()
    raw = args.html.read_bytes()
    errors: list[str] = []
    extension_by_page: dict[int, dict[str, Any]] = {}
    preterminal_by_page: dict[int, list[dict[str, Any]]] = {}
    original_compact = natural.compact_sample

    def extended_compact(page: Any, ticks: int) -> dict[str, Any]:
        sample = original_compact(page, ticks)
        key = id(page)
        observed = player_track_snapshot(page, 0)
        preterminal_by_page.setdefault(key, []).append(observed)
        terminal = any(q.get("termination") for q in sample.get("harpoon", []))
        if terminal and key not in extension_by_page:
            start = observed
            candidates = sorted(
                q["trackId"] for q in start["rows"]
                if not q["ownHarpoon"] and q["confirmed"] and
                (q["classification"] == "ASM" or q["isASM"] or
                 (q["domain"] == "AIR" and q["source"] not in {"VISUAL", "TEST"}))
            )
            timeline = [{"elapsedS": 0.0, **start}]
            for elapsed in range(SAMPLE_TICKS, POST_TERMINAL_TICKS + 1,
                                 SAMPLE_TICKS):
                timeline.append({"elapsedS": elapsed / 60,
                                 **player_track_snapshot(page, SAMPLE_TICKS)})
            extension_by_page[key] = {
                "candidateTrackIdsAtTerminal": candidates,
                "preTerminalTrace": preterminal_by_page[key],
                "timeline": timeline,
            }
        if key in extension_by_page:
            sample["trackDomainMemA"] = extension_by_page[key]
        return sample

    natural.compact_sample = extended_compact
    with natural.sync_playwright() as playwright:
        browser = natural.launch(playwright, False)
        scene = natural.run_scene(browser, raw, errors, natural.RANGE_M)
        repeat = natural.run_scene(browser, raw, errors, natural.RANGE_M) \
            if args.repeat else None
        browser.close()

    ext = scene.get("final", {}).get("trackDomainMemA")
    if ext is None and extension_by_page:
        ext = next(iter(extension_by_page.values()))
    ext = ext or {"candidateTrackIdsAtTerminal": [], "timeline": []}
    candidate_ids = set(ext["candidateTrackIdsAtTerminal"])
    terminal_snapshot = ext["timeline"][0] if ext["timeline"] else {}
    claimed_harpoon_track_ids = {
        int(q["claimedTrackId"]) for q in terminal_snapshot.get("launchRecords", [])
        if q.get("claimedTrackId") is not None
    }
    hostile_candidate_ids = candidate_ids - claimed_harpoon_track_ids
    preterminal_trace = [
        {"step": snap["step"],
         "rows": [q for q in snap["rows"] if q["trackId"] in candidate_ids],
         "launchRecords": snap.get("launchRecords", []),
         "postRunTruthDiagnosticOnly": snap.get("postRunTruthDiagnosticOnly", {})}
        for snap in ext.get("preTerminalTrace", [])
        if any(q["trackId"] in candidate_ids for q in snap["rows"])
    ]
    first_seen = {}
    for snap in preterminal_trace:
        for row in snap["rows"]:
            first_seen.setdefault(str(row["trackId"]), {
                "step": snap["step"], "row": row,
                "postRunTruthDiagnosticOnly": snap["postRunTruthDiagnosticOnly"]})
    candidate_rows = [
        {"elapsedS": snap["elapsedS"],
         "rows": [q for q in snap["rows"] if q["trackId"] in candidate_ids]}
        for snap in ext["timeline"]
    ]
    mem_rows = [q for snap in candidate_rows for q in snap["rows"]
                if q["memActive"]]
    final_ids = {q["trackId"] for q in (candidate_rows[-1]["rows"]
                                        if candidate_rows else [])}
    termination = next((q.get("termination") for q in scene["final"]["harpoon"]
                        if q.get("termination")), None)
    physical_launches = int(scene["final"]["sov"]["inventory"].get("launched", 0))
    # A radar file is an observation history, not a physical-object counter.
    # Closely spaced boosted missiles may legitimately leave one stale history
    # while two current files separate. Post-run truth is retained below only
    # to explain that history; it must never be product pass/fail authority.
    # The gameplay contract is that own-launch evidence stays distinct, stale
    # MEM files lose engagement authority, and every stale file expires.
    checks = {
        "pageErrors": not errors,
        "nativeHarpoonRelease": bool(scene["release"].get("fire", {}).get("ok")),
        "naturalM22Launch": scene["observations"].get("launched") is True,
        "nativeTerminalOutcome": termination is not None,
        "anonymousMissileCandidateObserved": bool(candidate_ids),
        "launchCorrelationDistinguishesOwnHarpoon":
            bool(claimed_harpoon_track_ids) and
            not (claimed_harpoon_track_ids & hostile_candidate_ids),
        "memoryStateObserved": bool(mem_rows),
        "memoryAuthorityWithheld": bool(mem_rows) and all(
            q["engagementAuthority"] == "WITHHELD" for q in mem_rows
        ),
        "candidateDroppedByTwentySeconds": bool(candidate_ids) and
        not (candidate_ids & final_ids),
        "postTerminalWindowTwentySeconds": bool(candidate_rows) and
        candidate_rows[-1]["elapsedS"] >= 20.0,
    }
    repeat_signature = None
    if repeat is not None:
        other = repeat.get("final", {}).get("trackDomainMemA")
        if other is None and len(extension_by_page) > 1:
            other = list(extension_by_page.values())[1]
        repeat_signature = other
        checks["fixedSeedRepeatExact"] = strict(ext) == strict(other)

    report = {
        "schema": "AEGIS_TRACK_DOMAIN_MEM_A_NATURAL_M22_LIFECYCLE_1",
        "pass": all(checks.values()),
        "candidate": {"file": args.html.name, "bytes": len(raw),
                      "sha256": hashlib.sha256(raw).hexdigest()},
        "seed": natural.SEED,
        "scenario": {"player": "CG_52_LATE_TICONDEROGA",
                     "defender": "SOVREMENNY_956",
                     "rangeM": natural.RANGE_M,
                     "postTerminalSeconds": POST_TERMINAL_TICKS / 60,
                     "trackOrMeasurementInjectionUsed": False,
                     "truthUsedForDecision": False},
        "checks": checks,
        "termination": termination,
        "physicalM22Launches": physical_launches,
        "postRunTruthDiagnosticOnly": {
            "historicalHostileFileCount": len(hostile_candidate_ids),
            "physicalM22LaunchCount": physical_launches,
            "countDifferenceIsNotPassFailAuthority": True,
            "reason": "CLOSE_LAUNCH_TRACK_HISTORY_MAY_INCLUDE_STALE_MEM_FILE",
        },
        "candidateTrackIdsAtTerminal": sorted(candidate_ids),
        "claimedHarpoonTrackIds": sorted(claimed_harpoon_track_ids),
        "hostileCandidateTrackIds": sorted(hostile_candidate_ids),
        "candidateFirstSeen": first_seen,
        "candidatePreTerminalTrace": preterminal_trace,
        "candidateTimeline": candidate_rows,
        "repeatSignature": repeat_signature,
        "errors": errors,
    }
    output = args.out / "natural-m22-mem-lifecycle.json"
    output.write_text(strict(report), encoding="utf-8")
    print(json.dumps({"pass": report["pass"],
                      "failed": [key for key, value in checks.items() if not value],
                      "candidateTrackIds": sorted(candidate_ids),
                      "samples": len(candidate_rows), "errors": errors},
                     ensure_ascii=False), flush=True)
    raise SystemExit(0 if report["pass"] else 1)


if __name__ == "__main__":
    main()
