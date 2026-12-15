#!/usr/bin/env python3
"""Fail-closed SOV_D static contract scaffold.

This is intentionally a preflight, not evidence that the system works.  It only
checks that a built candidate advertises the named D contracts and keeps the
packed-main container well formed.  Dynamic launcher, RF, guidance and combat
tests remain mandatory under VALIDATION_PLAN.md.
"""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path


PACKED_MAIN = re.compile(rb'(data-c55-index="13">)([^<]+)')


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def unpack(raw: bytes) -> bytes:
    matches = list(PACKED_MAIN.finditer(raw))
    if len(matches) != 1:
        raise ValueError(f"expected one packed main script, found {len(matches)}")
    return gzip.decompress(base64.b64decode(matches[0].group(2), validate=True))


def count(js: str, token: str) -> int:
    return js.count(token)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    raw = args.candidate.read_bytes()
    js_raw = unpack(raw)
    js = js_raw.decode("utf-8")

    # Named interfaces are deliberately tested instead of looking for an SM-2
    # alias.  If implementation naming must change, change DESIGN_CONTRACT.md
    # and this manifest together, with a recorded reason.
    required_tokens = {
        "earlyProfile": "9M38_URAGAN_EARLY_SIM",
        "systemId": "M22_URAGAN_D",
        "launcherProvider": "MS196_3S90_D",
        "radioCorrection": "M22_RADIO_CORRECTION_D",
        "midcourseState": "PSEUDO_INERTIAL_RC",
        "sarhAcquireState": "SARH_ACQUIRE",
        "sarhTrackState": "SARH_TRACK",
        "pnOnly": "PN_ONLY",
        "fragmentProfile": "M22_9M38",
        "renderSnapshot": "AEGIS_SOV_D_RENDER_SNAPSHOT_1",
    }
    token_counts = {name: count(js, token) for name, token in required_tokens.items()}

    provenance_tokens = {
        "earlyDirect": "PUBLIC_TECHNICAL_EARLY_9M38",
        "m1Analog": "ANALOG_9M38M1",
        "simTuned": "SIM_TUNED",
    }
    provenance_counts = {
        name: count(js, token) for name, token in provenance_tokens.items()
    }

    checks = {
        "candidateExists": args.candidate.is_file(),
        "packedMainUtf8": js_raw.decode("utf-8").encode("utf-8") == js_raw,
        "requiredContractsPresent": all(value > 0 for value in token_counts.values()),
        "provenanceClassesPresent": all(
            value > 0 for value in provenance_counts.values()
        ),
        "earlyProfileNotNamedM1": "9M38M1_URAGAN_EARLY" not in js,
    }

    with tempfile.TemporaryDirectory(prefix="sov-d-contract-") as temp:
        source = Path(temp) / "candidate.js"
        source.write_bytes(js_raw)
        syntax = subprocess.run(
            ["node", "--check", str(source)], capture_output=True, text=True
        )
        checks["javascriptSyntax"] = syntax.returncode == 0

    dynamic_gates = {
        "launcherInventoryReload": "NOT_RUN",
        "mr90ChannelAllocation": "NOT_RUN",
        "anonymousRadioCorrection": "NOT_RUN",
        "sarhPhysicalAcquisition": "NOT_RUN",
        "pnOnlyCallAudit": "NOT_RUN",
        "deterministicFuzeDamage": "NOT_RUN",
        "naturalAsmDefense": "NOT_RUN",
        "readOnlyWebgl": "NOT_RUN",
        "pairedRegression": "NOT_RUN",
        "broadRegression": "NOT_RUN",
    }
    passed = all(checks.values())
    report = {
        "schema": "AEGIS_SOV_D_CONTRACT_PREFLIGHT_1",
        "status": "PASS" if passed else "FAIL",
        "scope": "STATIC_PREFLIGHT_ONLY__NOT_A_SYSTEM_COMPLETION_GATE",
        "candidate": {
            "path": str(args.candidate),
            "bytes": len(raw),
            "sha256": sha256(raw),
            "javascriptBytes": len(js_raw),
            "javascriptSha256": sha256(js_raw),
        },
        "checks": checks,
        "requiredTokenCounts": token_counts,
        "provenanceTokenCounts": provenance_counts,
        "dynamicGates": dynamic_gates,
        "javascriptSyntaxStderr": syntax.stderr,
        "warning": (
            "A PASS here proves only named-contract presence and JS syntax. "
            "All dynamic gates remain NOT_RUN until separate evidence exists."
        ),
    }
    output = args.out / "contract-preflight.json"
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"status": report["status"], "output": str(output)}))
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()
