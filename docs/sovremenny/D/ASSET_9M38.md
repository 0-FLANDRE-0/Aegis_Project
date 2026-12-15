# SOV_D 9M38 render asset

This directory contains the offline-converted presentation asset for the early
M-22/9M38 simulation profile. It is not an authority for collision, guidance,
flight dynamics, seeker physics, or damage.

## Source and licence

- Title: **BUK Missile System**
- Author: **azlan**
- Platform: Sketchfab
- Source: <https://sketchfab.com/3d-models/buk-missile-system-7663f9fca2ce485da8c0fafcf2d40d10>
- Licence: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Original GLB SHA-256: `da39a0e53c14b31def6d92b472324bf5639f463f89201eacab0ea5631c7cfdfd`

Changes: the single indexed mesh was extracted without executing source data;
its uniform scale was baked from the authored 6.379413926866119 m length to the
published-family 5.55 m length; its three 1024 px PNG textures were reduced to
512 px WebP at quality 82. The source `+X` nose axis is retained in the
artifact; the renderer adapter rotates it +90 degrees about local Z to the
game's `+Y` flight-forward convention. The live presentation copy is uniformly
rescaled to the selected profile's 5.50 m displayed length. The 5.55 m artifact
remains the conservative offline clearance envelope and is not fed back into
flight physics.

The compressed source bytes are decoded once during module startup. Each live
missile receives copied typed arrays and its own material/texture objects: this
prevents the coordinate adapter from rotating shared source arrays twice and
allows one instance to be disposed without invalidating another. No renderer
object is exposed to the simulation.

## Product integration

`build.py` embeds the three reviewed gzip members before the packed main module
so the module can resolve them deterministically. The product then verifies the
schema/profile/presentation-only contract, decodes the source once, and routes
only the exact `9M38_URAGAN_EARLY_SIM` visual profile through the extracted
mesh. Other missile profiles retain their accepted renderer path.

Static integration gates require:

- all embedded asset nodes precede the packed module;
- manifest byte counts and SHA-256 values match;
- the exact profile branch occurs once;
- the candidate JavaScript passes syntax checking;
- two consecutive builds are byte-identical; and
- the product loads without a page or console error before ship selection.

The WebGL gate additionally checks 724 indexed triangles, a 5.500 ± 0.001 m
local-Y extent, identical bounds for two independently constructed instances,
and unchanged simulation truth hashes with 3D disabled/enabled.

## Reproduction

```bash
python docs/sovremenny/D/assets/convert_9m38_glb.py /path/to/buk_9m38_missile.glb
python docs/sovremenny/D/assets/verify_9m38_assets.py --source /path/to/buk_9m38_missile.glb
```

The converter accepts only the reviewed source SHA, writes deterministic gzip
members (`mtime=0`), and records the Pillow/libwebp versions in `manifest.json`.
The verifier checks artifact hashes, topology, the 5.55 m rendered length, WebP
dimensions, attribution, and byte-identical regeneration.
