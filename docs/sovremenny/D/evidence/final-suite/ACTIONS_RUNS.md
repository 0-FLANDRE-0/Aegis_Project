# SOV_D candidate Actions record

## First PR run — preserved failure

- Run: `49551542504`
- Head: `6dca50bbb2ba51508199857413fd34ac446ee302`
- Product manifest: PASS
- Exact candidate rebuild: PASS
- SOV_D static contract: PASS
- Failure step: `Audit script, JSON and ACTIVE call structure`
- Failure: `ModuleNotFoundError: No module named 'numpy'` while
  `geometry/verify_geometry.py` imported the offline source-mesh audit helper.

This is an Actions dependency/preflight failure, not a product result. The
frozen HTML bytes, physics constants, expectations and tolerances were not
changed. The correction pins `numpy==2.3.5`, matching the environment recorded
by the successful local geometry gate, and reruns the same candidate gate.

The complete immutable log remains at:
`https://github.com/0-FLANDRE-0/Aegis_Project/actions/runs/49551542504`.
