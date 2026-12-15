# SOV_B 최종 보고서

## 1. 결과

| 항목 | 값 |
|---|---|
| 기준 제품 | `Aegis_SIM_v48_WIP_DEFENSE_OODA_A.html` |
| 기준 SHA-256 | `1d2b25cd22813c0187d8578e1cd1489f821222674ecb01cddd344f98da88d13d` |
| 결과 제품 | `Aegis_SIM_v48_WIP_SOV_B.html` |
| 결과 크기 | 22,233,567 bytes |
| 결과 SHA-256 | `8b66c1da1b297e996d3cde9d4463e9a3f9862163897aa6d741e8c0477a93540e` |
| 결과 JS SHA-256 | `bc9131204cc7ff8c2f1019e24b1848c25f46028b5642aa4b3f3aaec6f2071df3` |
| 최종 묶음 | PASS, 293.316초 (최초); Actions 동등 환경 재검증 PASS, 311.240초 |
| Pull request | #81 (`sovremenny-sensor-b` → `defense-ooda-a`) |

## 2. IMPLEMENTED

- `SOVREMENNY_956`을 `SOV_B_EARLY_MR710_1`로 확장하고 센서 능력만
  활성화했다. 무장·EW 장비·항공 운용은 계속 꺼져 있다.
- 함종 중립 EMCON 소비자 `AIR_SEARCH_VOLUME`을 실제 장비
  `MR_710_FREGAT_MA` 하나에만 바인딩했다. 누락/손상/전원/override/master
  EMCON 판정은 기존 공용 장비 계약을 통과한다.
- 60 Hz 고정 시뮬레이션 안에서 20 Hz 기계 주사, 12 rpm, 앞뒤 두 패널을
  구현했다. 정확한 주사·RF 수치는 모두 `SIM_TUNED`다.
- 공용 `shipboardRadarEchoFieldWip13B13`의 익명 echo를 잡음 측정으로
  변환한 뒤 기존 TRACK-B/EKF에 넣는다. tracker 입력에는 truth/entity/profile
  식별자가 없다.
- SOV runtime만 독립 `FREGAT` RNG·회전자·누적기·통계를 소유한다.
  DDG/CG observer state shape에는 필드를 추가하지 않았다.
- 물리 방사원은 `MR-710 Fregat-MA / TOP STEER`, S-band family로 등록했다.
  수동 ESM은 하나의 회전 장비를 여러 접촉으로 쪼개지 않도록 프로필에
  명시된 sidelobe scan-fingerprint 계약과 공분산 배율을 사용한다.
- 뷰어의 `fregat_yaw` 계층만 시뮬레이션 회전각을 읽는다. 렌더러는 상태를
  쓰지 않는다. EMCON/손상 시 회전·방사와 표시 상태가 함께 멈춘다.
- MR-710 피해 박스, 저장/복원, FLEET NAV/EMCON UI를 연결했다. MODE/FIRE와
  모든 무장 재고는 닫힌 상태다.

## 3. 출처와 모델 경계

초기 Project 956의 MR-710/Top Steer, 후기 MR-760/Top Plate 교체 관계,
전투기급 230 km·미사일급 50 km·40개 track 수치는 공개 2차 자료인
[Wikipedia Sovremenny-class destroyer](https://en.wikipedia.org/wiki/Sovremenny-class_destroyer)를
식별·작업 기준으로 기록했다. 안테나 위치와 앞뒤 굽은 반사판 계층은
viewer v9.1 `fregat_yaw`의 `MODEL_REGISTRATION`이다.

정확한 장비 주파수·출력·회전수·빔·오차·Pd·클러터는 공개 확정값이
아니므로 제품에서 전부 `SIM_TUNED`로 구분한다. 특히 게임 계기 상한
230 km는 공개 탐지 수치에 맞춘 설계 선택이지 실장비 계기거리 주장이
아니다. 후기 MR-760/Top Plate는 ACTIVE 참조 0건이다.

## 4. TESTED

| 게이트 | 결과 | 주요 증거 |
|---|---:|---|
| 정적 계약 | 17/17 PASS | exact rebuild, packed main만 변경, 보호 함수 exact, truth token 0 |
| 자연 센서 | 22/22 PASS | 80초, 동일 seed 반복 byte-exact, page/core error 0 |
| 실제 3D | 7/7 PASS | hierarchy, 회전, EMCON 정지, 손상 비표시, read-only, GL error 0 |
| 기존 DDG/CG | 42/42 PASS | 두 함종 × idle/raid/damaged, 물리·combat RNG·observer·offboard 비교 |

GitHub Actions run `49475545313`에서는 제품 결함이 아닌 시각 검증기의
임의 RAF 대기 때문에 3D 회전 표본이 한 프레임 뒤처졌다. 동일
Playwright 1.55/Chromium 140에서 이를 재현했고, fixed tick 뒤 기존
read-only 렌더 어댑터를 명시적으로 한 번 실행하도록 검증기만 수정했다.
수정 후 시각 게이트 5회 연속 7/7, 전체 게이트도 다시 통과했다. 제품
HTML bytes/SHA, 기대값 및 허용오차는 바뀌지 않았다. 실패 증거와 수치는
`ACTIONS_VISUAL_SYNC_CLOSURE.md`에 보존했다.

자연 장면에는 항공기 14기가 있었고 SOV_B는 최종 11개 confirmed track
(AIR 10, SURFACE 1)을 유지했다. 296 plots 중 276이 기존 track에 연관되고
20 initiation, 0 rejection이었다. 활성 picture는 40개 장비 상한 아래였고
모든 공분산은 유한·양의 대각이었다. 동일 seed의 두 실행 JSON은
byte-exact였다.

80초 동안 자함 ESM에는 MR-710 물리 방사원 접촉이 정확히 1개였고 798
hits를 누적했다. 10초 활성 주사에서는 400 panel dwells와 두 회전을
기록했다. master EMCON, exact equipment `FORCE_SILENT`, 100% 모듈 손상은
각각 `MASTER_SILENT`, `OVERRIDE_SILENT`, `DAMAGE`로 방사를 차단했다.
손상·EMCON 저장/복원도 통과했다.

보호 함수 `trackEkfPredict`, `trackEkfUpdateRadar`, 공용 RF echo, 수평선,
EMCON 장비 결정, network, H3 attack, defense step, Pk와 피해 적용 해시는
기준판과 exact다.

## 5. APPROVED 범위

- 사용자가 지정한 초기형 소브레멘니 및 굽은 양면 회전 안테나를
  MR-710/Top Steer로 구현했다.
- 센서부터 선행하고 방공 미사일·조사기·CIWS는 뒤 단계로 분리했다.
- 공개되지 않은 값은 현실 장비 성능으로 포장하지 않고 게임용
  `SIM_TUNED` 값으로만 사용한다.

## 6. UNRESOLVED / 다음 단계

- SOV_B는 자체 탐지 track을 만들지만 무장과 전술 교전 소비자는 없다.
- MR-710의 정확한 실장비 RF·주사·오차 자료는 확보되지 않았다.
- 실폰 GPU 성능은 측정하지 않았다. 3D 검증은 SwiftShader software WebGL이다.
- 다음 M-22 단계 전에는 3R90/MR-90 실제 mount 수·좌표·차폐, 탄종
  `9M38` 대 `9M38M1`, 발사 전/후 지원 계약을 먼저 확정해야 한다.
- 첨부 인계서의 권고대로 `IlluminatorProvider`와 `LauncherProvider`를
  기존 SPG-62/Mk 41에 먼저 무변경 adapter로 도입한 뒤 MR-90/MS-196을
  추가해야 한다. SM-2의 Kappa/B4/Mk104/SPG-62 수치는 복사하지 않는다.

## 7. RELEASE

`RELEASE: NO`. 작업 브랜치 후보이며 main·기준 브랜치 병합, release,
tag는 사용자 결정 전 수행하지 않는다.
