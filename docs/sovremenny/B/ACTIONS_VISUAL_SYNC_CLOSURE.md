# SOV_B GitHub Actions visual synchronization closure

## Failed evidence retained

- Workflow run: `49475545313`
- Job: `152306125755`
- Candidate commit: `d89729092b8e4abdd27b954d211a232403644601`
- Product SHA-256: `8b66c1da1b297e996d3cde9d4463e9a3f9862163897aa6d741e8c0477a93540e`
- Static and sensor suites passed. The visual suite failed before the paired
  suite ran.

The same product and Playwright 1.55 / Chromium 140 combination reproduced the
failure locally on the second repeated visual run. There were no page, core or
WebGL errors. The failed state was:

| sample | rendered `fregat_yaw` | simulation angle | dwells |
|---|---:|---:|---:|
| active | -0.6283185307 | 0.6283185307 | 20 |
| moved | -0.6283185307 | 1.2566370614 | 40 |
| EMCON silent | -1.2566370614 | 1.2566370614 | 40 |

This is exactly one presentation frame of lag: the fixed-step state advanced,
the arbitrary 300 ms wait did not guarantee a requestAnimationFrame on the
throttled runner, and the later frame observed during the EMCON sample caught
up to the already-frozen simulation angle. It therefore made both
`rotationFollowsSimulation` and `emconFreezesVisualAndSimulation` fail even
though the sensor and EMCON state were correct.

## Correction

`verify_visual.py` now calls the existing read-only 3D adapter's `render()`
once after each deterministic fixed-tick transition, then samples both the
presentation node and simulation state. No product HTML, renderer code,
simulation state, expectation or tolerance changed. `run_suite.py` also emits
its already-bounded captured stdout/stderr on failure so a future Actions log
identifies the failing assertion directly.

## Local closure

- Playwright: 1.55.0
- Chromium: 140.0.7339.16, Playwright build 1187
- Corrected visual gate: 5/5 repeated runs passed, each 7/7 checks.
- Complete ordered gate: static 17/17, sensor 22/22, visual 7/7, existing
  DDG/CG paired 42/42; 311.240 seconds total.
- Product bytes/SHA remained exactly unchanged.

The GitHub Actions result for the corrected commit is recorded separately once
the branch HEAD has been pushed and evaluated. The failed run above remains
part of the evidence and is not reclassified as a product pass.
