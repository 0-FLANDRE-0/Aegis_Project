# SOV_D final paired and inherited regression summary

Frozen candidate:

- `Aegis_SIM_v48_WIP_SOV_D.html`
- SHA-256: `543370ce5dd1999e9cb0c454232be4a7033479278d65e3b574a4a442a94101df`
- Baseline: `Aegis_SIM_v48_WIP_SOV_C.html`
- Baseline SHA-256: `46790e9d4677eb8980f1a86ff7525d0807ff072a1ab2537ac710395c3789bd33`

No product source, coefficient, tolerance, or old expected value was changed by
this rerun.

## Results

| Gate | Functional result | Raw legacy report | Interpretation |
|---|---:|---:|---|
| DDG/CG paired, 6 scenes | 42/42 PASS | PASS | Physical state, combat RNG, hull/damage/fixed layout, inventory bound, existing observer state, offboard ports, and fault state match exactly. |
| SOV_C AK-630/MR-123 contract | 25/25 PASS | PASS | Four mounts, two directors, external direction, EMCON/damage locality and fixed-step behavior remain intact. |
| Natural CG Harpoon defense | 60/60 PASS | PASS | Both aspects and silent controls pass; deterministic repeat is exact. |
| SOV_C lifecycle functions | 31/31 PASS | 31/32, BLOCKED | The only raw failure is the old literal `saveSchemaRevisionCurrent`, which requires saved revision `SOV_C_AK630_MR123_1`. The D product correctly saves `SOV_D_M22_9M38_1`. Preflight, invalid-state zero mutation, load, engagement reset, session reset, ammo/timers, damage, EMCON and transient freshness all pass. |
| SOV_B MR-710 functional contract | 20/20 PASS | 20/22, FAIL | The two old expectations require a sensor-only ship with no weapons and `capabilities.weapons === false`. D intentionally installs four AK-630 mounts and M-22 and advertises `weapons:true, m22AirDefense:true`. Natural air/surface sensing, covariance, RF statistics, fixed-seed repeat, exact emitter, EMCON, damage, save/restore, command closure, no-truth facade and browser health pass. |

The three raw old-suite failures are version-bound expectations, not unexplained
runtime regressions. No expectation or tolerance was updated.

## Evidence digests

| File | SHA-256 |
|---|---|
| `ciws/ciws.json` | `559e3dc75a1d5ba341a0e5798642f74fc6e1b5e8cd508492e6e16d9e03553790` |
| `combat/combat.json` | `9e26832888a7a95ec203cad36461616ee4b007ed5d62346718618aa422ce1ad3` |
| `lifecycle/lifecycle.json` | `7bb138a20fa88593c5d9abb1f9d014ef7df7fbf2783e44a773d95e7e40a4c1f5` |
| `sensor/sensor.json` | `b362b15582bbc2e44737ef83a217c9050e5dc7476cf05546ce33492b4ca7a6a2` |
| `ddg-cg/baseline-comparison.json` | `3505d37506e973e16da60e68372838721d9c31f92f643766f4b952bb8f9d290c` |
