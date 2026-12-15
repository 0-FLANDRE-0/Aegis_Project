# SOV_C — AK-630M / MR-123 외부 지시식 CIWS

이 디렉터리는 초기형 Project 956의 CIWS 구현, 결정적 builder, 오프라인 형상
감사와 최종 제한 검증 증거를 담는다. 기준은 `Aegis_SIM_v48_WIP_SOV_B.html`,
결과는 `Aegis_SIM_v48_WIP_SOV_C.html`이다.

핵심 결정은 다음과 같다.

- AK-630M 포좌 4기는 **자체 탐색·추적 레이더가 없는 포좌**다.
- 레이더 사격통제는 별도 장비인 MR-123 Vympel(`Bass Tilt`) 2기가 맡는다.
- 좌현 MR-123은 좌현 전·후 포좌, 우현 MR-123은 우현 전·후 포좌에
  연결한다. 한 MR-123이 두 포좌를 통제할 수 있다는 공개 2차 자료와 모델
  배치는 일치하지만, Project 956의 정확한 배선은 `MODEL_LAYOUT_INFERENCE`로
  기록한다.
- 3D 원본 메시의 차폐는 **오프라인에서만** 계산했다. 게임의 2D/fixed-step
  상태가 차폐·포탑·지시기·발사 권위의 유일한 소유자다.
- 3D는 2D 상태의 yaw/pitch/firing 값만 읽어 기존 가동 노드를 표시한다.
  Three.js 메시·raycaster·프레임 상태를 전투 판단에 되먹이지 않는다.
- 자연 CG 하푼 양현 시험에서 각각 3발 직격 뒤 구조 파괴, SOV impact 0을
  기록했다. MR-123 또는 MR-710 silent 대조군은 발사 0·하푼 명중 1이다.

## 산출물

- [DESIGN.md](DESIGN.md) — 기능·데이터·권위·검증 계약
- [REPORT.md](REPORT.md) — 구현 결과·자연 전투·제한 회귀 최종 보고
- [GEOMETRY_AUDIT.md](GEOMETRY_AUDIT.md) — 모델 피벗과 차폐 감사 결과
- [audit_geometry.py](audit_geometry.py) — exact source triangle 오프라인 감사기
- [build_runtime_mask.py](build_runtime_mask.py) / [runtime-mask.json](runtime-mask.json) — 1° 보수 권위 마스크
- [build.py](build.py) / [sov_c_runtime.js](sov_c_runtime.js) — 결정적 제품 생성과 런타임
- [final-suite](evidence/final-suite) — static, CIWS, lifecycle, 자연전투, WebGL, paired 증거

## 재현

```sh
python docs/sovremenny/C/build_runtime_mask.py --check
python docs/sovremenny/C/build.py
python docs/sovremenny/C/run_suite.py \
  Aegis_SIM_v48_WIP_SOV_B.html \
  Aegis_SIM_v48_WIP_SOV_C.html \
  docs/sovremenny/C/evidence/final-suite
```

2° 감사는 설계 증거이고 런타임에는 1° 격자, 3×3 blocked 팽창, 네 모서리
clear 조건을 적용한다. 기계적 포각은 이 마스크와 별도로 교집합 판정한다.
