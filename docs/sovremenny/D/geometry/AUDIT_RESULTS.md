# SOV_D M-22 geometry audit results

Status: `TESTED` for offline generation and lookup integrity. Product runtime
integration is a separate SOV_D gate.

## One-degree audit

The audit used all `48,925` source-pinned SOV_A triangles and never read the
renderer. `clear fraction` is before conservative 3×3 dilation; runtime clear
cells are after dilation.

| source | kind | raw clear fraction | raw blocked | dilated blocked | runtime clear |
|---|---|---:|---:|---:|---:|
| orekh1 | 3R90/OP-3 illuminator | 0.589665 | 16,397 | 17,205 | 22,755 |
| orekh2 | 3R90/OP-3 illuminator | 0.588363 | 16,449 | 17,243 | 22,717 |
| orekh3 | 3R90/OP-3 illuminator | 0.645721 | 14,157 | 14,832 | 25,128 |
| orekh4 | 3R90/OP-3 illuminator | 0.664439 | 13,409 | 14,097 | 25,863 |
| orekh5 | 3R90/OP-3 illuminator | 0.699274 | 12,017 | 13,370 | 26,590 |
| orekh6 | 3R90/OP-3 illuminator | 0.699650 | 12,002 | 13,401 | 26,559 |
| shtilf | forward 3S90 clearance | 0.699725 | 11,999 | 12,751 | 27,209 |
| shtila | aft 3S90 clearance | 0.686762 | 12,517 | 13,801 | 26,159 |

The six 3R90 Orekh/OP-3 bitsets have six distinct SHA-256 values. The launcher bitsets
are also distinct. This is intentional: no side or fore/aft mask was mirrored.

## Generated artifacts

- `evidence/geometry-audit-1deg.json`
  - bytes: `5,472,044`
  - SHA-256: `4b974792dc44ee6194a2bd45bdfec8505f2bd1fc93393e028518f27f9d92e30c`
- `runtime-mask.json`
  - bytes: `58,485`
  - SHA-256: `0ea796c22476012be9ebc55a525fabd4a7674e24391e36f1de144ca4f51ae83a`
- `evidence/geometry-verification.json`
  - bytes: `380`
  - SHA-256: `3e465607035315ec8a4274e0b05007e6416d98767caf97a7b34a0926d5f2a44b`

## Verification

- two complete one-degree audit runs produced byte-identical `5,472,044` byte
  files with the same `4b9747…2e30c` SHA-256;
- generator output and committed runtime mask are byte-identical;
- phase-centre proxies reproduce the independently audited coordinates within
  2 mm;
- 192 deterministic runtime-clear cells were re-cast against the exact BVH;
- all re-cast centre/envelope rays remained clear;
- 0/359° wrap and elevation bounds are fail-closed;
- a corrupted pinned-source hash is rejected;
- renderer reads and runtime ray casts: zero.

Mechanical train/elevation bounds are deliberately not claimed by this audit.
Runtime launch/illumination is permitted only when both this mask and the
separate mechanical gate pass.
