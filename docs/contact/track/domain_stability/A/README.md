# TRACK domain/MEM stability A

This stage is a deterministic, reversible delta on the accepted SOV_D product.
It fixes two observation-picture failures without changing sensor or weapon
performance:

- noisy long-range elevation no longer turns a ship return into AIR on one hit;
- an established SURFACE file changes domain only after the existing repeated
  decisive-evidence contract is satisfied;
- accepted 2-D surface evidence is no longer suppressed by a fresh 3-D stamp;
- anonymous files continue to age and expire while radar equipment is offline;
- a coasting MEM file is presented as a neutral hollow/dashed symbol and never
  as a live red/orange missile merely because its last classification was ASM.

The live enemy interceptor remains an AIR/ASM threat while it is being
observed. After observations stop, the existing track manager may retain a
short prediction history; that history is labelled `MSL? MEM`, has engagement
authority `WITHHELD`, and expires through the normal TTL path.

## Contracts preserved

- no change to radar Pd, noise, RCS, beam or clutter physics;
- no change to EKF equations, gains, process coefficients or NIS gates;
- no change to TRACK-B assignment, Harpoon release/readiness, weapon, fuze,
  damage, ROE or save-schema code;
- no truth/entity identifier is used to retire, merge or reclassify a file;
- 3-D render/presentation remains read-only.

`patches.json` is the complete executable delta. `build.py` pins both the base
HTML and unpacked main script, applies exact scoped replacements, proves a
byte-exact inverse, and verifies that the packed outer HTML envelope is
unchanged.

## Verification

- component/domain contract: 14/14 PASS;
- protected function hashes: 14/14 byte-exact;
- equipment-offline lifecycle: 12/12 PASS;
- natural surface scenes, CG/DDG at 20/50/90 km: 7/7 checks per ship PASS;
- natural Harpoon vs two M-22 interceptors, repeated fixed seed: 11/11 PASS;
  own Harpoon correlation remains distinct, every MEM sample is `WITHHELD`,
  and all related histories disappear within 20 seconds of terminal outcome.

The close two-missile scene leaves one stale predecessor history while the two
current physical returns separate. This is retained rather than truth-merging
or widening gates: forced deletion/merge could hide one of the two real
missiles. It is diagnostic-only, neutral while in MEM, and expires normally.

Status: **TESTED candidate**. It is not a release and is not merged to main.
