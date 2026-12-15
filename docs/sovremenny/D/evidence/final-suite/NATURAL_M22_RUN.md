# Natural M-22 final-candidate run

## Command

```text
python3 docs/sovremenny/D/tests/verify_natural_m22_envelope.py Aegis_SIM_v48_WIP_SOV_D.html docs/sovremenny/D/evidence/final-suite
```

The command runs the default untracked Kh-35U control twice.  No `--single`
flag was used, so `fixedSeedRepeatExact` compares two independently initialized
browser scenes.

## Product identity

- HTML bytes: `22,509,852`
- HTML SHA-256:
  `543370ce5dd1999e9cb0c454232be4a7033479278d65e3b574a4a442a94101df`
- Packed main JavaScript SHA-256:
  `539df8c8b2d09b7334b34f9756015439d047f5a3e9a3afd36e4cd4b7a98d0058`

## Result

```json
{"pass":true,"checks":20,"failed":[],"seen":{"mr710Track":true,"autoQueue":true,"mr90Assigned":true,"m22Launch":true,"radioCorrection":true,"sarhSearch":false,"sarhAcquire":true,"sarhTrack":true,"physicalEcho":true,"acceptedCandidate":true,"mr90Emission":true,"legacyGuidanceActive":false,"maxLinkRx":38,"maxLinkTx":38,"maxRawEchoes":47,"maxCandidates":47,"maxSnr":153477.308266597,"asmObserved":true,"asmRetiredAfterObservation":true,"m22ProxDetonation":true},"errors":[]}
```

- `fixedSeedRepeatExact`: `true`
- First round: `PROX_DETONATION_MISS`, 16.897 m
- Second round: `PROX_DETONATION_KILL`, 11.696 m
- Hostile ASM retired: yes
- Track or measurement injection: no
- Product/source edit during this run: no

## Evidence integrity

`natural-m22-kh35-envelope.json`

- Bytes: `786,086`
- SHA-256:
  `583a1bb666bf1fa2b7b0d97d0fbab3a0fa84fc005c9002471ffdc0e16aa55f5e`
