# AEGIS v48 WIP — SOV_B status

## Publication

- Branch: `sovremenny-sensor-b`
- Stacked base: `defense-ooda-a@4aee9f4b5941f756c883cac78a22feababad70ef`
- Base product: `Aegis_SIM_v48_WIP_DEFENSE_OODA_A.html`
- Result: `Aegis_SIM_v48_WIP_SOV_B.html`
- Result bytes/SHA-256: `22,233,567` / `8b66c1da1b297e996d3cde9d4463e9a3f9862163897aa6d741e8c0477a93540e`
- Pull request: #81 (`sovremenny-sensor-b` → `defense-ooda-a`)
- Merge/release/tag: none

## IMPLEMENTED

- Early Project 956 MR-710 Fregat-MA / Top Steer only.
- Common anonymous RF echo → noisy measurement → TRACK-B/EKF.
- Exact AIR_SEARCH_VOLUME → MR_710_FREGAT_MA EMCON binding.
- Independent fixed-step scan/RNG, physical emitter/ESM, damage, save/load,
  FLEET NAV/EMCON, and read-only rotating `fregat_yaw` presentation.
- Weapons, fire control, ECM, CIWS and aviation remain absent.

## TESTED

- Static 17/17, natural sensor 22/22, software-WebGL 7/7.
- Existing DDG/CG paired regression 42/42.
- Deterministic exact rebuild and repeated natural scene exact.
- Page/core/GL errors 0.
- Actions run `49475545313` exposed a one-frame test synchronization race, not
  a product-state difference. It was reproduced under Playwright 1.55,
  corrected with an explicit read-only render sync, then passed 5/5 repeated
  visual runs and the complete ordered gate without changing product bytes.

## APPROVED

- The user selected the early non-planar-array Sovremenny configuration.
- Sensor-first sequencing precedes Uragan/9M38, MR-90 and close-in weapons.
- The published 230 km fighter-detection figure is secondary evidence; using
  it as the game instrument cap is explicitly SIM_TUNED.

## UNRESOLVED

- Exact MR-710 RF/performance data are not public-confirmed.
- M-22 variant, MR-90 geometry/support policy, 9M38 vs 9M38M1, and all weapons
  remain for later stages.
- Real-phone GPU performance is unverified.

## RELEASE

- `RELEASE: NO`
- Keep the stacked branch/PR unmerged until the user decides.
