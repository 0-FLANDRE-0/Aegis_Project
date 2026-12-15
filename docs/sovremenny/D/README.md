# SOV_D — M-22 Uragan / early 9M38 working profile

SOV_D adds the Project 956 medium-range air-defence chain on top of SOV_C.
It does not add Moskit, AK-130, RBU, torpedoes, Ka-27, or player-ship support.

The implementation keeps the launcher, fire-control resource, radio-correction
link, missile, seeker, fuze, damage, and renderer boundaries separate:

- two MS-196/3S90 single-rail launchers, 24 rounds each;
- six independent 3R90 Orekh/OP-3 fire-control/illumination stations;
- measured-track pseudo-inertial flight with radio correction;
- physical bistatic SARH acquisition and PN-only terminal guidance;
- dedicated deterministic RF-TDD and 70 kg fragmentation profiles;
- offline body-frame occlusion authority and read-only 3-D presentation;
- a narrow owner-local automatic self-defence adapter, not an Aegis OODA copy.

`9M38_URAGAN_EARLY_SIM` is a user-selected early-round simulation baseline.
Direct early-round values and later 9M38M1-family analog values are separated in
[`SOURCES.md`](SOURCES.md). Internal identifiers retaining `MR90` are legacy
compatibility keys; the physical display name is `3R90 Orekh / OP-3`.

## Rebuild

```bash
python3 docs/sovremenny/D/geometry/audit_geometry.py
python3 docs/sovremenny/D/geometry/build_runtime_mask.py
python3 docs/sovremenny/D/geometry/verify_geometry.py
python3 docs/sovremenny/D/build.py \
  Aegis_SIM_v48_WIP_SOV_C.html \
  Aegis_SIM_v48_WIP_SOV_D.html
```

The builder only accepts the pinned SOV_C input and the reviewed 9M38 asset
hashes. The generated HTML must be rebuilt byte-identically before packaging.

## Evidence

The final gate outputs are stored under `evidence/final-suite/`. A legacy B/C
test that asserts “Sovremenny has no weapons” or hard-codes the SOV_C save
revision is retained as a version-bound expectation, not counted as a SOV_D
regression. The D-specific lifecycle, save, missile, guidance, natural-combat,
and dynamic-render gates are authoritative for this stage.
