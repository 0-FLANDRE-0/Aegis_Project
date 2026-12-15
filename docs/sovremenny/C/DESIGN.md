# SOV_C AK-630M / MR-123 설계 계약

## 1. 이번 범위와 불변 조건

SOV_C는 SOV_B의 MR-710 탐색레이더를 보존한 채 소브레멘니 NPC에
AK-630M 4기와 MR-123 Vympel 사격통제 지시기 2기를 연결하는 단계다. M-22
Uragan/9M38, MR-90, Moskit, AK-130, RBU, 어뢰, EW와 Ka-27은 활성화하지
않는다. M-22 발사기 장전 애니메이션도 방공 미사일 기능 구현 뒤로 남긴다.

다음 계약은 구현 결과보다 우선한다.

1. 시뮬레이션 권위는 `SIM_FIXED_DT`의 2D/물리 상태에만 있다.
2. 3D 렌더러는 read-only다. 메시 위치·raycast·가시성은 시뮬 상태를 쓰지
   못한다.
3. 관측은 익명 RF echo → 잡음 측정 → TRACK-A/B/C 또는 CIWS local file
   경로를 따른다. 실제 표적 ID·숨겨진 위치를 판단 코드에 넘기지 않는다.
4. 기존 IFF·아군탄 보호·교전권한·OODA·피해·저장 계약을 우회하지 않는다.
5. Phalanx와 같은 결과를 만들기 위한 보상 튜닝은 하지 않는다.

## 2. 센서 구조 — 포좌 자체 레이더 없음

AK-630M 한 기를 Phalanx Block 1B처럼 자체 완결 센서/포탑으로 모델링하지
않는다. 장비 계약은 아래처럼 명시한다.

```text
AK630_MOUNT_C
  sensorArchitecture        = EXTERNAL_DIRECTOR
  integralSearchRadar       = false
  integralTrackingRadar     = false
  physicalEmitter           = false
  fireControlProviderId     = MR123_PORT | MR123_STARBOARD

MR123_VYMPEL_DIRECTOR_C
  equipment category        = FIRE_CONTROL
  physicalEmitter           = true
  provides                  = LOCAL_RF_FIRE_CONTROL_MEASUREMENT
  channelCapacity           = 1 target
  pairedMountCapacity       = 2 mounts on the same solution
```

공개 2차 자료는 A-213 Vympel-A 체계를 AK-630M 포좌, MR-123 계열
사격통제 레이더와 광학 추적기로 나누고, MR-123 한 기가 두 포좌를 통제할 수
있다고 설명한다. 모델에는 MR-123 형상 2기와 AK-630M 4기가 있다. 따라서
다음 연결을 채택한다.

| 지시기 | 모델 위치 (m) | 연결 포좌 | 근거 수준 |
|---|---:|---|---|
| `MR123_PORT` / `basstilt1` | `(5.916, -3.069, 17.071)` | `ak630pf`, `ak630pa` | 공개 체계 용량 + `MODEL_LAYOUT_INFERENCE` |
| `MR123_STARBOARD` / `basstilt2` | `(5.916, 3.076, 17.071)` | `ak630sf`, `ak630sa` | 공개 체계 용량 + `MODEL_LAYOUT_INFERENCE` |

한 현의 두 포좌는 **같은 표적·같은 지시기 측정**을 공유할 수 있지만, 서로
다른 두 표적을 동시에 담당하지 않는다. 각 포좌의 탄도해와 차폐 판정은
장착 위치가 다르므로 독립 계산한다. MR-710 cue만으로는 발사하지 않고,
MR-123의 신선한 local fire-control 측정이 있어야 한다.

MR-123의 광학 예비 통제는 공개 체계 구성에는 나타나지만, 정확한 전환·오차
자료가 부족하다. SOV_C 최초 구현에서는 넣지 않는다. 따라서 MR-123이
손상·전원 상실·EMCON 차단 상태면 해당 현 포좌는 자동 사격을 하지 않는다.

출처:

- `https://en.wikipedia.org/wiki/AK-630` — 체계 구성과 MR-123 1기/포좌 2기
  통제에 대한 공개 2차 자료
- `https://www.globalsecurity.org/military/world/russia/956-specs.htm` —
  Project 956의 AK-630 4기와 Bass Tilt 2기 수량(기존 SOV_A 등록 자료)
- `Sovremenny_Reference_Viewer_v9_1.html` — 위치·가동 노드

정확한 RF 성능, 스캔, 오차, 반응시간은 구현 전에 별도 동결하며 공개 확인이
안 된 값은 전부 `SIM_TUNED_NOT_REAL_EQUIPMENT_SPEC`으로 둔다.

## 3. 3D 차폐를 2D 권위로 굽는 방법

### 3.1 오프라인 추출

`audit_geometry.py`는 SOV_A가 보존한 원본 48,925개 삼각형과 가동부 피벗을
읽는다. 게임 HTML, Three.js, live renderer, truth entity는 읽지 않는다.

포좌별로 다음을 계산한다.

1. yaw 피벗과 pitch 피벗을 `(+X 함수, +Y 우현, +Z 위)`로 변환한다.
2. pitch 메시에서 총구 방향 최외곽점을 구해 총구 길이를 역산한다
   (네 포좌 모두 약 1.195 m).
3. 방위·고각마다 회전된 총구에서 300 m 광선을 쏜다.
4. 자기 포좌 메시만 제외하고 최초 교차 구조물과 거리를 기록한다.

지시기는 pitch 피벗을 RF 원점으로 쓰되 공개되지 않은 위상중심 오프셋을
만들지 않는다. 현재 2° 결과는 설계 감사다. 구현용 결과는 다음 계약으로
다시 생성한다.

```text
schema              SOV_C_OCCLUSION_MASK_1
grid                az 1°, elevation 1°
range               az 0..359°, elevation -20..+90°
query                인접 4개 셀이 모두 clear일 때만 clear
conservative margin blocked 셀을 az/el 각 1셀 팽창
mechanical limits    마스크와 별도 교집합
runtime mesh read    금지
```

다른 가동부는 감사에서 원본의 parked 자세로 보수적으로 포함했다. 구현용
마스크를 굽기 전 `모든 가동부 제외 + 고정 베이스 외피`와 비교해, 움직이는
총열 자세 때문에 생긴 허위 차폐를 분리한다. 양쪽 차이가 있는 셀은 clear로
완화하지 않고 원인 메시를 검토한다.

### 3.2 실행 중 판정

실행 중 한 발의 허용 조건은 다음 교집합이다.

```text
mount mechanical envelope
AND mount baked line-of-fire mask
AND assigned MR-123 mechanical envelope
AND assigned MR-123 baked line-of-sight mask
AND fresh external-director measurement
AND exact equipment power / damage / EMCON decision
AND existing friendly / IFF / ROE / local-defense authority
```

2D 지도에 그리는 사격 가능 호도 이 같은 질의를 샘플해 만든다. 별도 수작업
호를 두지 않는다. 함정 roll/pitch/heading은 표적 LOS를 body frame으로 바꿀
때 반영하고, 마스크 자체는 함체 고정 좌표다.

## 4. 3D 표시 계약

가동 노드는 이미 원본 계층에 존재한다.

| 런타임 상태 | 3D 노드 |
|---|---|
| 좌현 전방 포좌 yaw/pitch | `ak630pf_yaw` / `ak630pf_pitch` |
| 우현 전방 포좌 yaw/pitch | `ak630sf_yaw` / `ak630sf_pitch` |
| 좌현 후방 포좌 yaw/pitch | `ak630pa_yaw` / `ak630pa_pitch` |
| 우현 후방 포좌 yaw/pitch | `ak630sa_yaw` / `ak630sa_pitch` |
| 좌현 지시기 yaw/pitch | `basstilt1_yaw` / `basstilt1_pitch` |
| 우현 지시기 yaw/pitch | `basstilt2_yaw` / `basstilt2_pitch` |

렌더 어댑터는 fixed-step snapshot의 `bodyYawRad`, `elevationRad`, `firing`,
`muzzleEventSerial`만 읽는다. 프레임 보간은 표시용 사본에만 적용한다. 포탑
각도, 차폐, 추적 또는 명중 판정을 렌더 루프에서 수정하지 않는다.

## 5. Phalanx에서 재사용할 것과 분리할 것

| 영역 | 처리 |
|---|---|
| fixed-step 발사 누산기 | 공용화. 기존 Phalanx 출력 SHADOW exact 후 사용 |
| 포탑 yaw/elevation 서보·가속 제한 | 공용화. 프로필 입력으로 전환 |
| 점질량 탄도 적분 구조 | 공용화하되 AK-630 전용 탄종/탄도 프로필 사용 |
| swept projectile 충돌·피해 전달 | 기존 물리 경로 재사용 |
| 저장/복원 ammo·장비 lifecycle | 기존 스키마 형태를 프로필 기반으로 확장 |
| TRACK-A/B/C 연관·아군 보호 | 기존 익명 측정 계약 재사용 |
| OODA/local self-defense 권위 | 기존 소유권 유지, 새 우회 AI 금지 |
| `CIWS_BLOCK1B_SENSOR_MODEL` | **재사용 금지** |
| `c55SensorSweep`의 포좌 일체형 RF 원점 | **재사용 금지**. MR-123 provider로 분리 |
| 20 mm Mk244 탄도·분산·피해 | **재사용 금지** |
| Phalanx/SeaRAM 명칭·센서 손상 효과 | **재사용 금지** |

구조 리팩터링은 Phalanx 결과를 바꾸지 않는 커밋으로 먼저 한다. 예를 들면
`CloseInFireControlProvider`는 `PHALANX_INTEGRAL`과 `MR123_EXTERNAL` 두
구현을 가지며, 기존 함정은 전자를 그대로 받는다.

## 6. EMCON·피해·채널 수명주기

- MR-123 두 기만 `FIRE_CONTROL` 물리 방사 장비로 등록한다.
- AK-630 포좌는 emitter 등록을 갖지 않는다. UI에도 포좌 레이더 토글이 없다.
- master radiation silent 또는 MR-123 장비 override는 해당 provider의 새
  측정과 사격 권위를 차단한다. MR-710 대공 탐색이 켜져 있어도 대체하지
  않는다.
- 한 MR-123의 손상은 같은 현 포좌 2기의 RF 지시를 동시에 잃게 한다.
- 포좌 손상·수몰·탄약 고갈은 그 포좌만 막는다.
- director assignment, local files, 포탑 추적은 전투 transient다. 저장에는
  기존 정책대로 장비 손상·EMCON·탄약만 남기고 복원 뒤 재획득한다.

현재 `ciwsGameCanFireV1()`의 전역 `emconActive` 단일 검사는 그대로 복사하지
않는다. 정확한 `consumerId -> equipmentId` 결정을 provider에서 확인한다.

## 7. 한 SOV_C 안의 구현 순서

별도 후속 단계를 만들지 않고 SOV_C 내부 커밋으로 나눈다.

1. **공통 포탑/탄도 구조 분리** — DDG/CG Phalanx/SeaRAM byte·상태 동등성
2. **프로필과 외부 지시기 provider** — MR-123 SHADOW 측정, truth/RNG 감사
3. **4개 포좌·2개 채널 ACTIVE** — 동일 현 한 표적, mount별 탄도/차폐
4. **1° 마스크 내장과 3D read-only 동기화**
5. **손상·EMCON·저장·UI·자연 전투·광역 회귀**

SOV의 현재 blanket `createProfileCloseInRuntimeA(...)=[]`와
`sovDisabledCombatA()`를 한꺼번에 제거하지 않는다. profile capability가
`AK630_MR123_C`일 때만 close-in 방어 포트를 열고 공격/VLS/주포 API는 계속
fail-closed로 둔다.

## 8. 완료 게이트

- 정적: 포좌 emitter 0, integral radar 0, MR-123 emitter 2, 배선 4/4
- 형상: 1° 마스크 재생성 2회 SHA exact, live renderer 참조 0
- 형상 대조: 경계·무작위 방향을 원본 삼각형과 비교하고 false-clear 0
- 센서: MR-710 cue만으로 발사 0, MR-123 신선 측정 뒤에만 발사
- 채널: 현별 서로 다른 두 표적 동시 지시 0, 같은 표적 paired fire 허용
- EMCON: MR-123 차단 시 RF 측정/RNG/발사 0, 포좌 emitter 표시 0
- 보호: 아군 SAM/하푼/헬기 오교전·중복 공중 트랙 신규 퇴행 0
- 3D: 2D snapshot과 6개 노드 각도 일치, renderer mutation fingerprint 0
- 물리: AK-630 전용 탄도·분산·30 mm 피해, Phalanx 상수 참조 0
- 회귀: SOV_B MR-710, DDG/CG CIWS, TRACK-A/B/C, EMCON, OODA, save/load

## 9. 구현 전 아직 동결해야 할 수치

다음은 형상 감사 결과가 아니며 전투 결과에 맞춰 임의 확정하지 않는다.

- AK-630M 탄종, 포구속도, 탄중량, 분산, 발사율·burst 규칙, 탄약량
- 포탑 train/elevation 범위와 속도·가속도
- MR-123 탐색/추적 거리, 빔, 주사/지시 방식, 측정 오차와 반응시간
- low-altitude sea clutter와 광학 예비 통제 여부

공개 범위가 여러 개면 원값 범위와 게임 채택값을 함께 기록하고, 비공개 값은
`SIM_TUNED`로 동결한 뒤 자연 전투 전에 승인 가능한 표로 제시한다.
