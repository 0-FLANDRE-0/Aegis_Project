#!/usr/bin/env python3
"""Ordered SOV_B local gate: build/static, sensor, visual, existing-ship parity."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path); parser.add_argument("candidate", type=Path); parser.add_argument("out", type=Path)
    args = parser.parse_args(); args.out.mkdir(parents=True, exist_ok=True)
    jobs = [
        ("static", [sys.executable, "docs/sovremenny/B/verify_static.py", str(args.baseline), str(args.candidate), str(args.out / "static")]),
        ("sensor", [sys.executable, "docs/sovremenny/B/verify_sensor.py", str(args.candidate), str(args.out / "sensor")]),
        ("visual", [sys.executable, "docs/sovremenny/B/verify_visual.py", str(args.candidate), str(args.out / "visual")]),
        ("paired", [sys.executable, "docs/helicopter/F/verify_regression.py", str(args.baseline), str(args.candidate), str(args.out / "paired"), "--baseline-only", "--exclude-defense-ooda-a"]),
    ]
    rows = []; started = time.perf_counter()
    for name, command in jobs:
        t0 = time.perf_counter(); run = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
        row = {"suite": name, "status": "PASS" if run.returncode == 0 else "FAIL", "exitCode": run.returncode, "wallS": time.perf_counter() - t0, "stdout": run.stdout[-4000:], "stderr": run.stderr[-4000:]}
        rows.append(row); (args.out / "progress.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps({key: row[key] for key in ["suite", "status", "wallS"]}), flush=True)
        if run.returncode:
            # GitHub Actions previously exposed only the suite name while the
            # actionable check list remained captured in progress.json.  Echo
            # bounded diagnostics without changing any gate or expectation.
            if row["stdout"]:
                print(f"--- {name} stdout ---\n{row['stdout']}", flush=True)
            if row["stderr"]:
                print(f"--- {name} stderr ---\n{row['stderr']}", file=sys.stderr, flush=True)
            break
    result = {"schema": "AEGIS_SOV_B_SUITE_1", "pass": len(rows) == len(jobs) and all(row["status"] == "PASS" for row in rows), "rows": rows, "wallS": time.perf_counter() - started}
    (args.out / "SUMMARY.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    raise SystemExit(0 if result["pass"] else 1)


if __name__ == "__main__":
    main()
