# TRACK domain/MEM stability A — verification report

## Status

- **IMPLEMENTED:** yes
- **TESTED:** yes, for the candidate SHA below
- **APPROVED:** no; user acceptance is still required
- **UNRESOLVED:** one neutral stale predecessor history in the close two-M22 diagnostic scene
- **RELEASE:** no

## Build identity

| Item | Value |
|---|---|
| Base branch / commit | `sovremenny-m22-d` / `e06f6f68f54a80a443f3b179b0282a7f8068ce2a` |
| Base HTML | `Aegis_SIM_v48_WIP_SOV_D.html` |
| Base HTML SHA-256 | `543370ce5dd1999e9cb0c454232be4a7033479278d65e3b574a4a442a94101df` |
| Candidate HTML | `Aegis_SIM_v48_WIP_TRACK_DOMAIN_MEM_A.html` |
| Candidate SHA-256 | `0ed4585bcae4b18f97031d2023db1d8238c1eeef4c239be807ec8696ca384365` |
| Candidate unpacked main SHA-256 | `a3b7b88743f20d37afc9fc8e86cad4578a05598cc0a2dc8276474d99cf74fd83` |
| Executable replacements | 16 exact scoped replacements |
| Reversibility | byte-exact inverse PASS |
| Packed outer envelope | byte-exact PASS |

## Cause and correction

### Surface contact oscillating between SURFACE and AIR

CG elevation error grows to roughly 105 m at 50 km and 209 m at 100 km.
The previous classifier consumed the raw reconstructed height and wrote a fresh
3-D observation stamp before evaluating the established SURFACE state. A
single noisy air-like return could therefore bypass the intended repeated-hit
hysteresis, while later 2-D surface evidence was suppressed by that stamp.

The candidate:

1. derives a significant height lower bound from the existing range/elevation
   measurement sigmas;
2. captures domain state before mutating the accepted measurement;
3. evaluates classification before writing the 3-D observability stamp;
4. sends all accepted surface evidence to the classifier while preserving the
   existing 2-D EKF update; and
5. uses the existing configured domain-switch confirmation count.

No RF detection or EKF coefficient was changed.

### Enemy interceptor remaining as a live-looking SK icon

A live enemy 9M38 remains a legitimate AIR/ASM threat. Once observations stop,
the existing tracker may retain a short MEM prediction. Previously the last
hostile colour and `SK` label remained visible, and an equipment-offline early
return could freeze that file.

The candidate always ages tracks before the equipment-offline return. A MEM
file is drawn neutral gray, hollow and dashed, labelled `MSL? MEM` (or `MEM`),
and its existing authority path reports `WITHHELD`. Normal TTL/covariance rules
delete it; no truth lookup or forced deletion is used.

## Verification results

| Gate | Result | Evidence |
|---|---:|---|
| Component/domain contract | 14/14 PASS | `COMPONENT_RESULTS.json` |
| Protected RF/EKF/association/weapon hashes | 14/14 exact | `PROTECTED_HASH_RESULTS.json` |
| Offline equipment track lifecycle | 12/12 PASS | `OFFLINE_MEM_LIFECYCLE_RESULTS.json` |
| CG natural surface, 20/50/90 km | 7/7 PASS | `NATURAL_SURFACE_CG_RESULTS.json` |
| DDG natural surface, 20/50/90 km | 7/7 PASS | `NATURAL_SURFACE_DDG_RESULTS.json` |
| Natural Harpoon vs M-22, repeated seed | 11/11 PASS | `NATURAL_M22_MEM_RESULTS/natural-m22-mem-lifecycle.json` |
| SOV_D guidance isolation | 17/17 PASS | `SOV_D_GUIDANCE_ISOLATION_RESULTS.json` |
| SOV_D browser/save/lifecycle contract | 18/18 PASS | `SOV_D_BROWSER_CONTRACT_RESULTS.json` |
| JavaScript syntax | PASS | `node --check` on unpacked candidate |

Numerical component anchors:

- a ship-like echo with 105 m raw height error at 50 km produces 0 m
  significant height and remains SURFACE;
- a ship-like echo with 209 m raw height error at 100 km produces 0 m
  significant height and remains SURFACE;
- a real 1,200 m air target retains 990.6 m significant height and remains AIR;
- a low fast 235 m/s ASM remains AIR through Doppler/compact evidence;
- a SURFACE file needs three consecutive decisive AIR samples to transition;
  intervening surface evidence resets the streak.

Natural surface results:

- at 20 km both CG and DDG formed one stable SURFACE file;
- after establishment, `NOT_SURFACE_TRACK` Harpoon gate failures: 0;
- at 50/90 km the physical target was outside the tested natural RF/horizon
  opportunity; no false AIR-only file was manufactured.

Natural M-22/MEM results:

- own Harpoon launch was correlated separately as T2;
- all 81 sampled MEM rows had engagement authority `WITHHELD`;
- all related histories were absent 20 seconds after terminal outcome;
- two fixed-seed runs were byte-equivalent and page errors were zero.

## Close-launch history diagnostic

The natural scene launches two 9M38s close together. Three historical hostile
files appear: T4, T5 and T6. Post-run truth was used only to explain the result,
never by product logic or pass/fail decisions:

- T5 and T6 correspond to the two current physical missiles;
- T4 began on the first return, briefly switched toward the second close return,
  then remained as a stale predecessor while the two current files separated.

Forcing file count to equal physical-object count would require hidden truth or
could merge one of two real threats. NIS gates and TRACK-B assignment were
therefore left byte-identical. T4 is harmless in the operator picture because
it becomes neutral MEM, has no engagement authority, and expires normally.
A future observation-lineage alias may hide uniquely proven superseded files,
but must preserve the existing 0.8–3 km multi-target separation regression.

## Inherited evidence debt

The older SOV_D natural-M22 script reports three unrelated pre-existing checks:
two MR-123 ESM accumulation assertions and one radio-correction assertion. The
new candidate passes its dedicated natural M-22/MEM, guidance-isolation and
browser contracts. No expected value or tolerance was changed in this stage,
and the inherited rows are retained under `evidence/` rather than relabelled as
candidate passes.

## Scope audit

The protected-hash gate proves byte identity for echo synthesis, SPQ surface
attempt, EKF predict/radar/surface/Cartesian update, SPY global assignment,
TRACK-B selection, Harpoon gate/readiness, intercept Pk, and ARH measurement
evidence/acceptance. Weapon flight, fuze, damage, ROE, IFF and save schema are
outside the executable delta.
