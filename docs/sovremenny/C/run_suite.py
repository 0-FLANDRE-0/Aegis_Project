#!/usr/bin/env python3
"""Ordered SOV_C gate with fail-fast evidence and bounded diagnostics."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent


def write(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    mandatory = [
        (
            "static",
            [
                sys.executable,
                "docs/sovremenny/C/verify_static.py",
                str(args.baseline),
                str(args.candidate),
                str(args.out / "static"),
            ],
        ),
        (
            "geometry-mask",
            [
                sys.executable,
                "docs/sovremenny/C/build_runtime_mask.py",
                "--check",
            ],
        ),
        (
            "ciws-contract",
            [
                sys.executable,
                "docs/sovremenny/C/verify_ciws.py",
                str(args.candidate),
                str(args.out / "ciws"),
            ],
        ),
        (
            "lifecycle",
            [
                sys.executable,
                "docs/sovremenny/C/verify_lifecycle.py",
                str(args.candidate),
                str(args.out / "lifecycle"),
            ],
        ),
        (
            "natural-combat",
            [
                sys.executable,
                "docs/sovremenny/C/verify_combat.py",
                str(args.candidate),
                str(args.out / "combat"),
            ],
        ),
    ]
    visual = HERE / "verify_visual.py"
    legacy = (
        "legacy-ddg-cg",
        [
            sys.executable,
            "docs/helicopter/F/verify_regression.py",
            str(args.baseline),
            str(args.candidate),
            str(args.out / "paired"),
            "--baseline-only",
            "--exclude-defense-ooda-a",
        ],
    )

    rows: list[dict[str, object]] = []
    started = time.perf_counter()

    def record(name: str, command: list[str]) -> bool:
        before = time.perf_counter()
        run = subprocess.run(
            command,
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        row = {
            "suite": name,
            "status": "PASS" if run.returncode == 0 else "FAIL",
            "exitCode": run.returncode,
            "wallS": time.perf_counter() - before,
            "command": command,
            "stdout": run.stdout[-8000:],
            "stderr": run.stderr[-8000:],
        }
        rows.append(row)
        write(args.out / "progress.json", rows)
        print(
            json.dumps(
                {key: row[key] for key in ("suite", "status", "wallS")},
                ensure_ascii=False,
            ),
            flush=True,
        )
        if run.returncode:
            if row["stdout"]:
                print(f"--- {name} stdout ---\n{row['stdout']}", flush=True)
            if row["stderr"]:
                print(
                    f"--- {name} stderr ---\n{row['stderr']}",
                    file=sys.stderr,
                    flush=True,
                )
        return run.returncode == 0

    passed = True
    for name, command in mandatory:
        if not record(name, command):
            passed = False
            break

    if passed:
        if visual.exists():
            passed = record(
                "visual",
                [
                    sys.executable,
                    "docs/sovremenny/C/verify_visual.py",
                    str(args.candidate),
                    str(args.out / "visual"),
                ],
            )
        else:
            rows.append(
                {
                    "suite": "visual",
                    "status": "UNIMPLEMENTED",
                    "exitCode": None,
                    "wallS": 0,
                    "command": None,
                    "stdout": "",
                    "stderr": "SOV_C verify_visual.py is not present; reported, not waived as PASS.",
                }
            )
            write(args.out / "progress.json", rows)
            print(
                json.dumps(
                    {"suite": "visual", "status": "UNIMPLEMENTED", "wallS": 0},
                    ensure_ascii=False,
                ),
                flush=True,
            )

    if passed:
        passed = record(*legacy)

    required_order = [
        "static",
        "geometry-mask",
        "ciws-contract",
        "lifecycle",
        "natural-combat",
        "legacy-ddg-cg",
    ]
    required = set(required_order)
    completed = {str(row["suite"]) for row in rows if row["status"] == "PASS"}
    result = {
        "schema": "AEGIS_SOV_C_SUITE_1",
        "pass": passed and required <= completed,
        "rows": rows,
        "wallS": time.perf_counter() - started,
        "policy": {
            "failFast": True,
            "mandatoryOrder": required_order,
            "visualAbsentStatus": "UNIMPLEMENTED",
            "broadRegression": "NOT_RUN__LIMITED_SOV_C_AND_LEGACY_DDG_CG_PRIORITY",
        },
    }
    write(args.out / "SUMMARY.json", result)
    raise SystemExit(0 if result["pass"] else 1)


if __name__ == "__main__":
    main()
