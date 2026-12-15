# SOV_D 설계 계약 — M-22 Uragan / 초기형 9M38

## 1. 범위와 완료 단계

SOV_D는 SOV_C의 초기형 Project 956 NPC 함정에 M-22 Uragan 함대공 체계만
추가하는 누적 단계다. SOV_C의 MR-710 Fregat-MA, MR-123/AK-630M, 함체·피해
및 파랑 응답은 그대로 유지한다.

이번 단계의 기능 범위는 다음과 같다.

- 함수·함미 MS-196/3S90 단장 발사기 2기
- 발사기별 24발, 총 48발의 초기형 9M38 재고
- 발사기별 독립 약 12초 차탄 공급 상태기계
- 3R90 Orekh/OP-3 조명 지시기 6기와 6개 표적 채널
- 관측 트랙 기반 초기/중기 예측 비행과 무선수정
- 실제 RF 에코 기반 SARH 획득 후 비례항법 종말유도
- 기존 공통 SAM 비행·신관·파편·피해·종말 파이프라인 재사용
- 오프라인 기하 마스크 기반 발사 경로와 지시기 시선 차폐
- 2D fixed-step 상태를 읽기만 하는 발사기·지시기·9M38 3D 표시

모스킷, AK-130, RBU, 어뢰, Ka-27, 신규 전술 AI와 상세 탄고 내부 애니메이션은
SOV_D 범위가 아니다. M-22 자연 방어 어댑터는 기존 OODA 전체를 소브레멘니에
복제하지 않고, 검증된 관측 트랙과 기존 방어 명령 경로만 좁게 연결한다.

## 2. 형상과 제원

제품 프로필 ID는 `9M38_URAGAN_EARLY_SIM`으로 둔다. 이는 사용자가 선택한
초기형 작업 프로필이며, 모든 초기 Project 956의 역사적 탑재탄을 확정하는
주장이 아니다. 후기 9M38M1이나 9M317 값을 초기형 직접값으로 가장하지 않는다.

| 항목 | 게임 채택 | provenance | 비고 |
|---|---:|---|---|
| 발사 질량 | 685 kg | `PUBLIC_TECHNICAL_EARLY_9M38` | 초기 9M38 직접값 |
| 전장 외피 | 5.55 m | `PUBLIC_FAMILY_DIMENSION` + `ANALOG_9M38M1` | 계열 공개 5.50 m보다 보수적인 모델·차폐 외피 |
| 동체 직경 | 0.400 m | `ANALOG_9M38M1` | 후기 계열 공개 형상을 초기 작업 외피로 채택 |
| 날개 스팬 | 0.702 m | `ANALOG_9M38M1` | 초기형 직접 정밀값으로 표기 금지 |
| 조종면 스팬 | 0.860 m | `ANALOG_9M38M1` | 발사 clearance 반경 0.430 m의 보수 외피; 초기형 직접값으로 표기 금지 |
| 탄두 질량 | 70 kg | `PUBLIC_TECHNICAL_EARLY_9M38` | 기존 파편 피해 모델에 별도 프로필로 연결 |
| 모터 | 단실 이중모드 고체모터 | 이중모드 `PUBLIC_TECHNICAL_EARLY_9M38`; 단실 `ANALOG_9M38M1` | 단일 추력으로 단순화 금지 |
| 총 연소시간 | 약 15 s | `PUBLIC_SECONDARY_TECHNICAL` | M1의 19.35 s를 복사하지 않음 |
| 공개 속도 범위 | 850–1000 m/s | `PUBLIC_TECHNICAL_RANGE` | 1200 m/s 지속 순항으로 사용 금지 |
| 기동 앵커 | 약 19 g | `PUBLIC_SECONDARY_TECHNICAL` | 구조 극한이 아니라 운용 앵커 |
| 공개 교전 범위 | 3.5–25 km, 조건부 최대 30 km | `PUBLIC_TECHNICAL_RANGE` | 발사 판정은 실제 게임 비행 검증으로 제한 |
| 공개 교전 고도 | 약 25 m–18/20 km | `PUBLIC_TECHNICAL_RANGE` | 해면 클러터 포함 검증 필요 |

추력 단계, 비추력, 공력계수, 정확한 질량 중심과 서보 제한은 공개치가 아니므로
`SIM_TUNED`다. 이 값들은 사후 명중률 보상값이 아니라 위 공개 질량·연소시간·속도
범위를 재현하는 물리 앵커로만 결정한다.

렌더 모델은 공개 가족 전장 5.55 m에 맞춘 균일 배율을 사용한다. 렌더 메시의
실측 스팬을 공력 또는 차폐 권위로 되먹이지 않는다. 공력·차폐는 위 표의 공개
및 `ANALOG_9M38M1`로 구분해 둔 보수적 물리 외피를 사용한다.

## 3. 유도 데이터 계약

### 3.1 상태기계

```text
PRELAUNCH_CUE
  -> PSEUDO_INERTIAL_RC
  -> SARH_ACQUIRE
  -> SARH_TRACK
  -> COAST_REACQUIRE | TERMINATE
```

- `PRELAUNCH_CUE`: 함 센서가 만든 관측 트랙의 위치, 속도, 공분산과 측정시각을
  적재한다. 실제 표적 ID·숨은 위치는 적재하지 않는다.
- `PSEUDO_INERTIAL_RC`: 미사일 INS 예측과 익명 무선수정 패킷으로 비행한다.
  패킷은 관측 위치·속도·공분산·측정시각만 가진다.
- `SARH_ACQUIRE`: 배정된 3R90 Orekh/OP-3 조명기의 직접파와 물리 반사 에코를 빔·도플러·거리·SNR
  게이트로 획득한다. 고정 거리나 실제 표적 ID로 획득을 강제하지 않는다.
- `SARH_TRACK`: SARH 측정/EKF가 권위를 얻은 뒤에만 PN-only 종말유도를 사용한다.
- `COAST_REACQUIRE`: 최근 관측 상태를 짧게 예측할 수 있지만 truth 보정은 금지한다.
  기한·짐벌·에너지·배터리 계약을 넘으면 기존 종료기로 퇴역시킨다.

9M38M1 기술교범의 발사 후 약 3초 무선수정 시작, 2.6–14초 제어 활성,
약 0.6초 포착 확인과 PN 계수 3.5 -> 4.0은 `ANALOG_9M38M1` 검증 범위다.
고정 전환 시간이나 고정 전환 거리로 구현하지 않으며 초기 함상 9M38의 직접
제원이라고 표시하지 않는다.

### 3.2 유도법과 공통 코어

9M38의 종말유도는 `PN_ONLY`다. SM 계열의 Kappa, Dynamic B4 loft, APN, ZEM
보정값이나 Mk 41 발사 전환을 9M38에 적용하지 않는다. 다만 다음 공통 기능은
중복 구현하지 않고 기존 코어를 사용한다.

- SI 단위 6-DOF/질점 적분과 대기·중력
- 관측 DTO, EKF, SARH RF 에코·클러터 프런트엔드
- 결정적 신관 신호 누적, CPA 기반 기폭, 파편 피해
- swept 충돌, 종말 기록과 장면 객체 수명주기

공통 코어의 장비 종속점은 provider로 분리한다.

```text
LauncherProvider
  inventory / gate / request / fixed-step / reset / save

IlluminatorProvider
  assign / reserve / release / world state / beam / emission decision

RadioCorrectionProvider
  anonymous measured-track packet / latency / age / availability
```

3R90 Orekh/OP-3을 `SPG62`라는 별칭으로 등록하거나 MS-196을 VLS cell로 가장하는 것은
금지한다. 기존 DDG/CG는 provider가 없을 때 byte-equivalent 기존 경로를 쓴다.

## 4. 발사기·탄고 계약

함수 `shtilf`, 함미 `shtila`는 서로 독립이다.

```text
READY
 -> FIRE
 -> RAIL_CLEAR
 -> ARM_RETURN
 -> DRUM_INDEX
 -> HOIST_TRANSFER
 -> RAIL_LOAD
 -> READY
```

- 초기 상태는 공개 총량 24발을 보존하는 파생 상태 모델로 레일 준비탄 1발 +
  탄고 23발이다(`DERIVED_TOTAL_PRESERVING_STATE_MODEL`).
- 발사 순간 레일탄만 소비하고, 다음 탄은 기능 상태기계가 약 12초에 공급한다.
- 12초는 탄고 전체 장전 시간이 아니라 한 발사기의 차탄 발사 간격이다.
- 함수와 함미는 동시에 또는 서로 다른 시각에 재장전할 수 있다.
- 재장전 중인 발사기는 사격 요청을 보류하거나 다른 발사기로 넘기며, 탄이
  순간이동하거나 빈 slot 번호가 압축되어서는 안 된다.
- 세부 드럼·승강기 내부 메시가 없어도 기능 상태·시간과 레일탄 표시가 먼저
  권위를 가진다.
- 발사 clearance는 전장 5.55 m, 반경 0.430 m인 9-ray swept envelope와
  기계적 train/elevation gate의 교집합이다. 누락 마스크는 fail-closed다.

저장에는 발사기별 ready 여부, 탄고 잔탄, 재장전 상태와 남은 시간을 보존한다.
비행 중 미사일·일시적인 3R90/OP-3 배정은 기존 전투 객체 수명주기 정책을 따른다.

## 5. 3R90 Orekh/OP-3 채널 계약

모델에 존재하는 `orekh1..orekh6` 여섯 장비를 각각 독립된 물리 emitter와
사격통제 채널로 등록한다.

- 최대 동시 조명 표적: 가용·가시 3R90/OP-3 수, 상한 6
- 한 3R90/OP-3: 한 표적
- 기본 salvo policy: 표적당 2발
- 표적당 2발은 영구 물리 상한이 아니라 공개자료 충돌을 반영한 프로필 정책
- 총 12발 지원은 `SECONDARY_WORKING_MODEL`; 확정 1차 제원으로 표기 금지
- 같은 표적을 향한 복수 미사일은 배정 3R90/OP-3의 조명을 공유할 수 있다.
- 7번째 표적은 채널이 날 때까지 HOLD하며 다른 표적의 채널을 훔치지 않는다.
- 손상, 전원 상실, 정확한 장비 EMCON 차단 또는 차폐는 해당 3R90/OP-3만 막는다.
- 범주 안 다른 지시기가 방사 가능하다는 이유로 차단 장비를 허용하지 않는다.

미사일 발사 시점부터 3R90/OP-3 채널을 예약해 중기 무선수정 자원과 종말 조명을 함께
관리한다. 공개자료만으로 함상 무선수정 송신기가 각 조명기와 동일한 물리 장비인지
확정할 수 없으므로 이 결합 예약은 `SIM_TUNED_RESOURCE_MODEL`이다. 정확한 송신
파형·갱신률·서보·capture 임계값도 `SIM_TUNED`다.

## 6. 권위·정보 비누수·결정성

1. 전투 권위는 `SIM_FIXED_DT`에만 있다.
2. 트랙·무선수정·교전 소비자는 실제 표적 entity ID나 truth 위치를 읽지 않는다.
3. truth는 RF 반사체 생성, swept 충돌, 신관/피해와 `AFTER_ACTION_TRUTH`
   사후 기록 경계에서만 허용한다.
4. 미사일·3R90/OP-3·발사기 RNG는 기존 전역 RNG를 소비하지 않는 장비별 결정적
   스트림을 쓴다.
5. 3D는 `AEGIS_SOV_D_RENDER_SNAPSHOT_1`만 읽으며 시뮬 상태·RNG·차폐에 쓰지
   않는다.
6. 배속 1/8/16/64에서 같은 fixed tick 입력은 같은 상태를 만든다.
7. EMCON은 exact equipment 판정으로 연결하며 범주 `.some()` 우회는 금지한다.
8. 알 수 없는 프로필, 손상된 마스크, 모호한 채널 배정은 fail-closed다.

## 7. 구현 단계 게이트

1. **D0 정적/자산**: 프로필·출처·모델 배율·오프라인 차폐 산출물.
2. **D1 발사기**: 비-VLS 재고·12초 차탄 공급·손상·저장·2D 상태.
3. **D2 3R90/OP-3·무선수정 자원**: 6표적 채널, 익명 관측 패킷, EMCON·차폐.
4. **D3 비행/SARH**: 초기형 9M38 물리, 실제 에코 획득, PN-only, 신관·피해.
5. **D4 자연 방어**: 실제 ASM과 자연 센서 트랙을 사용한 좁은 SOV 방어 어댑터.
6. **D5 렌더/수명주기**: 공유 9M38 자산, 레일탄·비행탄, read-only 증명.
7. **D6 회귀**: SOV_C, DDG/CG, UI/WebGL/저장/배속과 최종 광역 회귀 1회.

각 게이트는 독립 증거를 남기며, 선행 게이트 실패 상태에서 후속 기능을 쌓지
않는다. 계약 fixture의 성공을 자연 전투 PASS로 대체하지 않는다.
