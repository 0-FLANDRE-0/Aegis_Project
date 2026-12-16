#!/usr/bin/env python3
"""Byte-hash protected RF/EKF/weapon functions for TRACK_DOMAIN_MEM_A."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
PACKER = ROOT / "docs/contact/track/B/build.py"
BASE = ROOT / "Aegis_SIM_v48_WIP_SOV_D.html"
CANDIDATE = ROOT / "Aegis_SIM_v48_WIP_TRACK_DOMAIN_MEM_A.html"
DEFAULT_OUT = HERE / "PROTECTED_HASH_RESULTS.json"

PROTECTED = (
    "shipboardRadarEchoFieldWip13B13",
    "spq9bSurfaceAttemptWip13B1",
    "trackEkfPredict",
    "trackEkfUpdateRadar",
    "trackEkfUpdateSurfaceRadar2D",
    "trackEkfUpdateCartesianPosition",
    "spyGlobalAssignmentsV36",
    "trackBSelectB",
    "harpoonGateA",
    "surfaceMissileTrackReadinessWip13C4",
    "computeInterceptPk",
    "_v1UpdateArhMeasurementCore",
    "arhRfTargetEvidenceWip13B12",
    "arhRfCandidateAcceptedWip13B12",
)


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def load_packer() -> Any:
    spec = importlib.util.spec_from_file_location("protected_hash_packer", PACKER)
    if spec is None or spec.loader is None:
        raise RuntimeError("PACKER_IMPORT_FAILED")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def strict(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2,
                      allow_nan=False, sort_keys=True) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=BASE)
    parser.add_argument("--candidate", type=Path, default=CANDIDATE)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    util = load_packer()
    base_raw, candidate_raw = args.baseline.read_bytes(), args.candidate.read_bytes()
    base, candidate = util.unpack(base_raw), util.unpack(candidate_raw)
    rows = []
    for name in PROTECTED:
        scope = {"function": name, "occurrence": 0}
        try:
            a0, a1 = util.scope_span(base, scope)
            b0, b1 = util.scope_span(candidate, scope)
            left = base[a0:a1].encode("utf-8")
            right = candidate[b0:b1].encode("utf-8")
            rows.append({"symbol": name, "baselineSha256": digest(left),
                         "candidateSha256": digest(right), "exact": left == right})
        except Exception as error:
            rows.append({"symbol": name, "exact": False,
                         "error": f"{type(error).__name__}:{error}"})
    report = {
        "schema": "AEGIS_TRACK_DOMAIN_MEM_A_PROTECTED_HASH_RESULTS_1",
        "baseline": {"file": args.baseline.name, "sha256": digest(base_raw)},
        "candidate": {"file": args.candidate.name, "sha256": digest(candidate_raw)},
        "rows": rows,
        "checks": {
            "allSymbolsResolved": all("error" not in row for row in rows),
            "allProtectedFunctionsByteExact": all(row.get("exact") is True for row in rows),
        },
    }
    report["pass"] = all(report["checks"].values())
    args.out.write_text(strict(report), encoding="utf-8")
    print(strict(report), end="")
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
