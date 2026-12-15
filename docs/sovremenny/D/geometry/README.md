# SOV_D M-22 geometry authority

This directory generates the offline line-of-sight authority used by the
Project 956 M-22 implementation. It does **not** ray-cast the live renderer and
does not feed a Three.js pose back into simulation.

## Sources

- Geometry: source-pinned `docs/sovremenny/A/meta.json.gz` and
  `geometry.bin.gz` (`48,925` triangles, `81` meshes).
- Decoder/BVH: the reviewed SOV_C offline helper. Its hash is embedded in the
  audit. The SOV_C AK-630/MR-123 mask remains independent.
- 9M38 clearance envelope:
  - `5.55 m` length: exact public 9M38M1 family dimension, used
    conservatively around the approximately `5.50 m` early 9M38.
  - `0.860 m` control span: published 9M38M1-family analog, adopted only as
    a conservative early-profile clearance envelope (`ANALOG_9M38M1`).
  - collision cylinder radius: `0.430 m`.

The public dimensions describe only the missile envelope. 3R90 Orekh/OP-3 phase-centre
proxies and 3S90 rail socket offsets are model measurements and are explicitly
tagged `MODEL_DERIVED_*`; they are not presented as equipment specifications.

## Sources and rays

- `orekh1` … `orekh6`: one ray from an independently derived phase-centre
  proxy. No port/starboard mirroring is imposed.
- `shtilf`, `shtila`: centre plus eight circumference rays around the 9M38
  swept cylinder. The full source launcher assembly is excluded from its own
  test; other articulated assemblies remain in their parked source pose.

The grid covers azimuth `0..359°` and elevation `-20..90°` at `1°`. A blocked
cell is conservatively dilated to its `3×3` Chebyshev neighbourhood. Runtime
queries require all four enclosing samples to be clear. Missing, malformed, or
out-of-range data is blocked.

## Authority split

The mask answers geometry occlusion only. The runtime must also pass a
separate mechanical train/elevation gate. Either failure blocks launch or
illumination. 3R90 Orekh/OP-3 has a yaw joint in the supplied model but no pitch joint;
the simulation may retain a two-axis RF beam while 3-D renders yaw only.

## Reproduction

```bash
python docs/sovremenny/D/geometry/audit_geometry.py
python docs/sovremenny/D/geometry/build_runtime_mask.py
python docs/sovremenny/D/geometry/build_runtime_mask.py --check
python docs/sovremenny/D/geometry/verify_geometry.py
```

The final verifier checks pinned hashes, deterministic regeneration, six
independent 3R90 masks, fore/aft launcher independence, 0/359° wrap,
fail-closed corruption, and deterministic re-projection of runtime-clear cells
against the exact source BVH.
