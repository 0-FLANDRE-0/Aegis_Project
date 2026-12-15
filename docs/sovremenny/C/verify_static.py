#!/usr/bin/env python3
"""SOV_C deterministic build, integration-seam and protected-core audit."""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import importlib.util
import json
import re
import subprocess
import tempfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def packed(raw: bytes) -> tuple[bytes, re.Match[bytes]]:
    matches = list(re.finditer(rb'(data-c55-index="13">)([^<]+)', raw))
    if len(matches) != 1:
        raise AssertionError(f"packed main count must be 1, found {len(matches)}")
    match = matches[0]
    return gzip.decompress(base64.b64decode(match.group(2), validate=True)), match


def spans(source: str, name: str) -> list[str]:
    """Use the established lightweight named-function scanner."""
    out: list[str] = []
    for match in re.finditer(rf"function\s+{re.escape(name)}\s*\(", source):
        brace = source.find("{", match.end())
        depth = 0
        quote = None
        escaped = False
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
                    out.append(source[match.start():index + 1])
                    break
    return out


def function_hashes(source: str, name: str) -> list[str]:
    return [sha(row.encode("utf-8")) for row in spans(source, name)]


def load_builder():
    spec = importlib.util.spec_from_file_location("sov_c_builder", HERE / "build.py")
    builder = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(builder)
    return builder


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    builder = load_builder()
    baseline_raw = args.baseline.read_bytes()
    candidate_raw = args.candidate.read_bytes()
    baseline_js_raw, baseline_match = packed(baseline_raw)
    candidate_js_raw, candidate_match = packed(candidate_raw)
    baseline_js = baseline_js_raw.decode("utf-8")
    candidate_js = candidate_js_raw.decode("utf-8")

    rebuilt, rebuilt_js, build_metadata = builder.build_bytes(baseline_raw)
    _, canonical_mask, mask_sha = builder.load_runtime_mask()
    _, runtime_hashes = builder.runtime_bundle()

    protected_names = [
        "trackEkfPredict",
        "trackEkfUpdateRadar",
        "shipboardRadarEchoFieldWip13B13",
        "radarHorizonKm",
        "emconEquipmentDecisionB",
        "networkFixedStepG",
        "attackEvaluateH3",
        "defenseStepE",
        "computeInterceptPk",
        "applyInterceptResult",
    ]
    intentional_names = [
        "makeSovProfileA",
        "createProfileCloseInRuntimeA",
        "prepareWeaponsD",
        "stepWeaponsD",
        "sovGeometryA",
        "physicalShipRenderStateB",
    ]
    protected = {
        name: {
            "baseline": function_hashes(baseline_js, name),
            "candidate": function_hashes(candidate_js, name),
        }
        for name in protected_names
    }
    intentional = {
        name: {
            "baseline": function_hashes(baseline_js, name),
            "candidate": function_hashes(candidate_js, name),
        }
        for name in intentional_names
    }
    helper_counts = {
        name: len(re.findall(rf"function\s+{re.escape(name)}\s*\(", candidate_js))
        for name in builder.RUNTIME_HELPERS
    }
    anchors_before = {
        name: baseline_js.count(anchor) for name, anchor in builder.PATCH_ANCHORS.items()
    }

    prefix_unchanged = (
        baseline_raw[:baseline_match.start(2)]
        == candidate_raw[:candidate_match.start(2)]
    )
    suffix_unchanged = (
        baseline_raw[baseline_match.end(2):]
        == candidate_raw[candidate_match.end(2):]
    )
    mask_prelude = (
        "const SOV_C_RUNTIME_MASK=Object.freeze("
        f"{canonical_mask});"
    )
    source_filter = (
        "SOV_REG_A.hitboxes.filter(b=>!/^비활성 (?:ak630pf|ak630sf|ak630pa|"
        "ak630sa|basstilt1|basstilt2)\\./.test(b.name))"
    )
    checks = {
        "baselinePinned": sha(baseline_raw) == builder.BASELINE_SHA256,
        "baselineJavascriptPinned": sha(baseline_js_raw)
        == builder.BASELINE_JAVASCRIPT_SHA256,
        "candidateOutputName": args.candidate.name == builder.OUTPUT_NAME,
        "deterministicExactRebuild": rebuilt == candidate_raw
        and rebuilt_js == candidate_js_raw,
        "onlyPackedMainChanged": prefix_unchanged and suffix_unchanged,
        "candidateJavascriptUtf8": candidate_js_raw.decode("utf-8").encode("utf-8")
        == candidate_js_raw,
        "allBaselineAnchorsUnique": all(value == 1 for value in anchors_before.values()),
        "runtimeHelpersExactlyOnce": all(value == 1 for value in helper_counts.values()),
        "runtimeMaskCanonicalExact": candidate_js.count(mask_prelude) == 1,
        "runtimeMaskTokenConsumed": builder.MASK_TOKEN not in candidate_js,
        "runtimeMaskSixSources": all(source_id in json.loads(canonical_mask)["sources"] for source_id in builder.MASK_SOURCE_IDS),
        "protectedCoreExact": all(
            row["baseline"] and row["baseline"] == row["candidate"]
            for row in protected.values()
        ),
        "intentionalFunctionsChangedOnlyOnce": all(
            len(row["baseline"]) == len(row["candidate"]) == 1
            and row["baseline"] != row["candidate"]
            for row in intentional.values()
        ),
        "profilePatchBeforeFreeze": "sovCProfilePatchC(p,R);\n return deepFreezeShipProfileV48Wip09(p);" in candidate_js,
        "sovCloseInFactoryDispatch": "return sovCCreateCloseInRuntimeC(profile,navigation);" in candidate_js,
        "sovPrepareReturnsContext": "e.context=sovCPrepareWeaponsC(r,e,context);" in candidate_js,
        "sovFixedStepNarrowException": "if(sovNoEquipmentA(r)&&!sovCHasActiveCloseInC(r))continue;" in candidate_js,
        "renderUsesPresentationSnapshot": "sovCiwsC:sovCRenderCloseInSnapshotC(r)" in candidate_js,
        "renderAdaptersReadSnapshotOnly": all(
            token in candidate_js
            for token in [
                "sovCRenderSyncFittingsC(this,st)",
                "sovCRenderSyncCiwsC(this,st)",
                "...sovCRenderContractAuditC(this)",
            ]
        ),
        "inactiveFunctionalSourceBoxesReplaced": source_filter in candidate_js
        and "boxes.push(...sovCDamageBoxesC().map(sovMaterialBoxA));" in candidate_js,
        "buildMetadataConsistent": build_metadata["candidateHtmlSha256"]
        == sha(candidate_raw)
        and build_metadata["candidateJavascriptSha256"] == sha(candidate_js_raw)
        and build_metadata["maskCanonicalSha256"] == mask_sha
        and build_metadata["bundleSha256"] == runtime_hashes["bundleSha256"],
    }

    with tempfile.TemporaryDirectory(prefix="sov-c-static-") as temp:
        js_path = Path(temp) / "candidate.js"
        js_path.write_bytes(candidate_js_raw)
        syntax = subprocess.run(
            ["node", "--check", str(js_path)], capture_output=True, text=True
        )
        checks["javascriptSyntax"] = syntax.returncode == 0

    report = {
        "schema": "AEGIS_SOV_C_STATIC_GATE_1",
        "pass": all(checks.values()),
        "checks": checks,
        "baseline": {
            "name": args.baseline.name,
            "bytes": len(baseline_raw),
            "sha256": sha(baseline_raw),
            "javascriptSha256": sha(baseline_js_raw),
        },
        "candidate": {
            "name": args.candidate.name,
            "bytes": len(candidate_raw),
            "sha256": sha(candidate_raw),
            "javascriptSha256": sha(candidate_js_raw),
        },
        "inputs": {
            "runtime": str(builder.RUNTIME_PATH.relative_to(ROOT)),
            "runtimeSha256": runtime_hashes["runtimeSha256"],
            "mask": str(builder.MASK_PATH.relative_to(ROOT)),
            "maskCanonicalSha256": mask_sha,
            "bundleSha256": runtime_hashes["bundleSha256"],
        },
        "anchorCountsInBaseline": anchors_before,
        "runtimeHelperCountsInCandidate": helper_counts,
        "protectedFunctions": protected,
        "intentionallyChangedFunctions": intentional,
        "buildMetadata": build_metadata,
        "javascriptSyntaxStderr": syntax.stderr,
    }
    (args.out / "static.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "pass": report["pass"],
                "checks": len(checks),
                "failed": [key for key, value in checks.items() if not value],
            },
            ensure_ascii=False,
        )
    )
    raise SystemExit(0 if report["pass"] else 1)


if __name__ == "__main__":
    main()
