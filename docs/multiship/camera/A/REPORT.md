# ENEMY_CAMERA_A verification report

## Status

- **IMPLEMENTED:** yes
- **TESTED:** yes
- **APPROVED:** no; user acceptance required
- **UNRESOLVED:** none in the new enemy-camera path
- **RELEASE:** no

## Build identity

| Item | Value |
|---|---|
| Base branch / commit | `track-domain-mem-a` / `5d0dcdaabb8fe5a27dbb0f4879ab9207c1727a76` |
| Base HTML | `Aegis_SIM_v48_WIP_TRACK_DOMAIN_MEM_A.html` |
| Base HTML SHA-256 | `0ed4585bcae4b18f97031d2023db1d8238c1eeef4c239be807ec8696ca384365` |
| Candidate HTML | `Aegis_SIM_v48_WIP_ENEMY_CAMERA_A.html` |
| Candidate SHA-256 | `9c49e1e8e6692136a6a3ba4c24075b8af6d4dfddd67d463deb8927cfc9b1a92c` |
| Candidate unpacked main SHA-256 | `ca2b3e78f4b6f47c5f38a563332771933f656ca56503529af8db791f1c6ac77e` |
| Executable replacements | 3 exact scoped replacements |
| Reversibility / outer envelope | byte-exact PASS / byte-exact PASS |

## Implemented behavior

The existing physical-fleet renderer already creates a presenter for every
`PHYSICAL_ACTIVE` NPC ship and already supports following any presenter through
`navalFocusB`. This stage exposes that existing path in the operator UI without
creating a second camera or reading a sensor track.

1. `CONTROLS → CAMERA` receives `external3DEnemyShipBtn` labelled `적함 보기`.
2. It deterministically chooses the first active `role === 'ENEMY'` runtime by
   entity ID and calls the existing `focusPhysicalShipB(entityId)` path.
3. While focused it reads `내 함선 보기`; a second deliberate press returns to
   the own-ship camera.
4. The existing top-bar ally/own-ship button remains in its original location
   and retains its pointer/touch behavior.
5. Switching to a physical ship clears only competing presentation states:
   missile follow, test-hulk focus, helicopter focus, component inspection and
   normalized camera pan. Sensor, track, engagement and save state are untouched.
6. If the selected enemy runtime retires, the existing fleet synchronizer drops
   the presenter and clears the stale focus. If no enemy is deployed, the button
   reports that condition and performs zero mutation.

The WIP13A `표적함 보기` remains unchanged. It is a test damage hulk and is not
silently reinterpreted as the actual hostile NPC ship.

## Verification

| Gate | Result | Evidence |
|---|---:|---|
| Desktop pointer enemy-camera contract, 1100×800 | 22/22 PASS | `results/ENEMY_CAMERA_RESULTS.json` |
| Mobile touch enemy-camera contract, 832×384 | 22/22 PASS | same |
| Enemy-absent safety, 832×384 | 6/6 PASS | same |
| Protected RF/EKF/association/weapon functions | 14/14 byte-exact | `PROTECTED_HASH_RESULTS.json` |
| SOV_D browser/save/lifecycle contract | 18/18 PASS | `BROWSER_CONTRACT_RESULTS.json` |
| JavaScript syntax | PASS | unpacked main through `node --check -` |
| Deterministic rebuild | PASS | candidate SHA unchanged on rebuild |

Observed enemy-focus camera distance was 283.58 world metres in both pointer and
touch scenes, below the 310 m framing limit. Both scenes used the real
`SHIP_SCENARIO_ENEMY_A` presenter, retained the existing ally control, cleared
all competing camera modes, produced zero page/core/runtime faults and preserved
the complete operational-state serialization byte-for-byte while paused.

## Existing harness note

The older `docs/multiship/G/verify_fleet.py --suite camera` still passed its
initial real-pointer ally focus, camera movement, return and read-only checks.
It then stopped at its later `#modeFleetBtn` step because that legacy script
expects the retired tab to be directly visible after closing 3D, while the
current window UI keeps it inside its normal window. No expected value or
tolerance was changed. The new focused browser contract covers the preserved
ally pointer/touch round trip as well as the new enemy path.

The unmodified legacy command was rerun against the final candidate. Its raw
timeout trace is preserved as `LEGACY_FLEET_CAMERA.log`; the failure point is
the invisible retired direct-tab assumption, not an enemy-camera assertion.

## Scope audit

Only `installPhysicalFleetRendererB` changed. Radar RF physics, EKF,
association, IFF/ROE, weapons, guidance, fuzes, damage, tactical AI and save
schemas are byte-identical to the base candidate. The camera continues to be a
read-only presentation consumer; its knowledge is not fed into tracks or
engagement decisions.
