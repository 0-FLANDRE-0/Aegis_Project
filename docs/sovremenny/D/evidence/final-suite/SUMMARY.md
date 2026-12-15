# SOV_D frozen-candidate validation summary

## Candidate

- Product: `Aegis_SIM_v48_WIP_SOV_D.html`
- Bytes: `22,509,852`
- SHA-256: `543370ce5dd1999e9cb0c454232be4a7033479278d65e3b574a4a442a94101df`
- Packed JavaScript SHA-256: `539df8c8b2d09b7334b34f9756015439d047f5a3e9a3afd36e4cd4b7a98d0058`
- Baseline: `Aegis_SIM_v48_WIP_SOV_C.html`
- Baseline SHA-256: `46790e9d4677eb8980f1a86ff7525d0807ff072a1ab2537ac710395c3789bd33`

The candidate bytes were frozen before this final suite. None of these runs
changed product code, physics coefficients, expectations or tolerances.

## Results

| Area | Result |
|---|---:|
| Static exact rebuild | 22/22 PASS |
| M-22 runtime contract | 26/26 PASS |
| 9M38 render asset | 8/8 PASS |
| Browser lifecycle/save | 18/18 PASS |
| Terminal/fuze isolation | 13/13 PASS |
| Guidance isolation | 17/17 PASS |
| Low-altitude actual flight path | 14/14 PASS; 12 cases, 0 `SEA_IMPACT` |
| Geometry/runtime mask | PASS; 6 independent 3R90 masks |
| Natural Kh-35U integration | 20/20 PASS; exact fixed-seed repeat |
| WebGL read-only render | 8/8 PASS |
| Dynamic launcher/3R90 joints | 13/13 PASS |
| DDG/CG paired regression | 42/42 PASS |
| Inherited AK-630/MR-123 | 25/25 PASS |
| Inherited natural Harpoon defense | 60/60 PASS |
| SOV_C lifecycle functionality | 31/31 PASS |
| SOV_B MR-710 functionality | 20/20 PASS |
| Provenance/truth/read-only audit | PASS |

The final natural Kh-35U scene used no defender track or measurement injection.
The first 9M38 produced `PROX_DETONATION_MISS` at 16.897 m; the second produced
`PROX_DETONATION_KILL` at 11.696 m. Both independently initialized browser
scenes had an exact result signature.

Three raw inherited-suite assertions remain intentionally visible: one old
`SOV_C` save-revision literal and two old sensor-only expectations that require
no weapons. The corresponding D functionality passes; no expectation or
tolerance was changed to turn those raw reports green. See `paired/SUMMARY.md`.

## Known limits

- The command-only sea-clearance correction removes premature low-altitude
  sea collision without changing PN, thrust, aerodynamics, fin limits or
  position/velocity state.
- Range-limited stationary cases remain: 25 km / 200 m ends `LOW_SPEED` after
  440.878 m closest approach; 30 km / 200 m ends after 4,771.521 m; 30 km /
  5 km ends after 2,955.815 m. These are recorded, not tuned away.
- The short positive-control scene consumes radio correction and physical
  3R90/SARH, but its 3R90 assignment before launch means it is not proof of a
  clean non-overlapping radio-correction-then-SARH phase boundary.
- Moskit, AK-130, RBU/torpedo, Ka-27, detailed reload animation and player-own
  Sovremenny operation remain outside SOV_D.

## Evidence map

- `core/core-suite-summary.json`: exact commands, tool versions and core gates.
- `natural-m22-kh35-envelope.json` and `NATURAL_M22_RUN.md`: final natural
  detection-to-damage scene and deterministic repeat.
- `renderer/`: WebGL screenshots and read-only/dynamic-pose reports.
- `paired/SUMMARY.md`: inherited DDG/CG/SOV_B/SOV_C regression classification.
- `provenance-audit.json`: source tags, naming, truth boundary and scope audit.
