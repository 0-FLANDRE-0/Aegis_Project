# SOV_D narrow gates

These gates are deliberately narrower than the final browser and natural
combat suites.

- `runtime_contract.js` executes the checked-in launcher/3R90 runtime in an
  isolated VM and verifies 2×24 inventory, independent 12 s feed cycles, six
  target channels with a fail-closed seventh request, an observed-track DTO
  without a truth reference, and missing-mask denial.
- `verify_static.py` verifies the pinned SOV_C input, deterministic rebuild,
  packed-JavaScript syntax, required contracts, offline asset hashes, and a
  protected sensor/AI function set.

If the D product or builder is absent, `verify_static.py` exits `2` and writes
`NOT_RUN`; it never treats a missing product as a pass.  These tests do not
claim physical RF acquisition, browser/WebGL, save/load, natural ASM combat,
or broad regression coverage.

`verify_natural_m22_envelope.py` is the later browser integration gate for the
physical chain.  Its default Kh-35U control starts with no defender track and
requires native MR-710 observation before AUTO, MS-196 release, observed-track
radio correction and 3R90 SARH can act.  The pinned final-candidate result and
the deliberately separate low-altitude/Kh-32 stress interpretations are in
`NATURAL_M22_ENVELOPE_RESULTS.md` and
`natural-m22-final-summary.json`.

`verify_low_altitude_flight.py` is the focused command/physics regression for
the 9M38 rail-release sea-clearance defect.  It runs the actual common
`updateMissile` and BODY-6DOF path at 60 Hz for 12/25/30 km, 200 m and 5 km,
stationary and 250 m/s closing targets, repeats the matrix bit-exactly, and
proves the accepted ESSM guard/config/PN functions remain byte-identical.  It
does not claim RF-front-end performance or turn a physical miss into a hit.
