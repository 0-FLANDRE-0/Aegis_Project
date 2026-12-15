# SOV_C 설계 준비 — AK-630M / MR-123 외부 지시식 CIWS

이 디렉터리는 초기형 Project 956의 CIWS 구현에 앞서 고정한 설계 계약과
오프라인 형상 감사를 담는다. 현재 제품 HTML이나 전투 코드는 바꾸지 않았다.
권위 제품은 계속 `Aegis_SIM_v48_WIP_SOV_B.html`이다.

핵심 결정은 다음과 같다.

- AK-630M 포좌 4기는 **자체 탐색·추적 레이더가 없는 포좌**다.
- 레이더 사격통제는 별도 장비인 MR-123 Vympel(`Bass Tilt`) 2기가 맡는다.
- 좌현 MR-123은 좌현 전·후 포좌, 우현 MR-123은 우현 전·후 포좌에
  연결한다. 한 MR-123이 두 포좌를 통제할 수 있다는 공개 2차 자료와 모델
  배치는 일치하지만, Project 956의 정확한 배선은 `MODEL_LAYOUT_INFERENCE`로
  기록한다.
- 3D 원본 메시의 차폐는 **오프라인에서만** 계산한다. 게임의 2D/fixed-step
  상태가 차폐·포탑·지시기·발사 권위의 유일한 소유자다.
- 3D는 2D 상태의 yaw/pitch/firing 값만 읽어 기존 가동 노드를 표시한다.
  Three.js 메시·raycaster·프레임 상태를 전투 판단에 되먹이지 않는다.

## 산출물

- [DESIGN.md](DESIGN.md) — 기능·데이터·권위·검증 계약
- [GEOMETRY_AUDIT.md](GEOMETRY_AUDIT.md) — 모델 피벗과 차폐 감사 결과
- [audit_geometry.py](audit_geometry.py) — exact source triangle 오프라인 감사기
- [geometry-audit.json](evidence/geometry-audit.json) — 2° 설계 감사 원시값
- [coverage-audit.svg](evidence/coverage-audit.svg) — 방위/고각 차폐 시각화

## 재현

```sh
python docs/sovremenny/C/audit_geometry.py
sha256sum docs/sovremenny/C/evidence/geometry-audit.json \
  docs/sovremenny/C/evidence/coverage-audit.svg
```

감사기의 기본 격자는 방위 2°, 고각 2°이며 `-20°..+90°`를 검사한다. 이는
기계적 포각 제원이 아니라 설계 검토 범위다. 실제 내장 마스크는 구현
커밋에서 1° 격자로 다시 굽고, 기계적 포각과 별도로 적용한다.
