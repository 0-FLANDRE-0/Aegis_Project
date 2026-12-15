# SOV_D — M-22 Uragan / 초기형 9M38 구현 보고서

> 최종 후보: `Aegis_SIM_v48_WIP_SOV_D.html`
> 기준 제품: `Aegis_SIM_v48_WIP_SOV_C.html`
> 최종 HTML: `22,509,852` bytes / SHA-256 `543370ce5dd1999e9cb0c454232be4a7033479278d65e3b574a4a442a94101df`
> 압축 main JS SHA-256: `539df8c8b2d09b7334b34f9756015439d047f5a3e9a3afd36e4cd4b7a98d0058`

## 상태

### IMPLEMENTED

- 구형 Project 956용 `M22_URAGAN_D`와 초기형 작업 프로필
  `9M38_URAGAN_EARLY_SIM`을 추가했다.
- 함수·함미 MS-196/3S90 단장 발사기 2기, 발사기당 24발(레일 1 + 탄고
  23), 총 48발과 서로 독립인 약 12초 재장전 상태기계를 구현했다.
- 여섯 물리 `3R90 Orekh / OP-3` 지시기를 독립 사격통제/조명 자원으로
  등록했다. 소스에 남은 `MR90_*` 문자열은 호환용 내부 ID이며, 물리 장비의
  표시 명칭은 3R90/OP-3다.
- 관측 트랙 기반 `PRELAUNCH_CUE -> PSEUDO_INERTIAL_RC -> SARH_ACQUIRE
  -> SARH_TRACK` 계약을 구현했다. 중기는 의사관성 + 무선수정, 종말은
  물리 3R90 직접파/반사 에코를 쓰는 공통 SARH/EKF + PN-only 경로다.
- 전용 685 kg 비행체, 70 kg 파편탄두, 약 15초 이중모드 모터, 6DOF-lite,
  결정론적 RF-TDD 신관 및 damage key를 등록했다.
- 발사기 2기와 3R90 6기의 1도 오프라인 차폐 마스크, exact-device EMCON,
  손상·전원·기계각 fail-closed 판정을 연결했다.
- 관측 트랙만 소비하는 owner-local 자동방어 어댑터를 추가했다. 기존 Aegis
  OODA, Mk 41, SPG-62, SM-2/ESSM 프로필을 소브레멘니에 복제하지 않는다.
- 사용자 제공 9M38 GLB를 5.55 m presentation-only 자산으로 변환하고,
  발사기 yaw/pitch와 3R90 yaw를 read-only snapshot에서 구동한다.
- 저고도 직접 LOS가 레일 이탈 직후 비행탄을 해면으로 끌어내리던 결함을
  9M38 전용 예측 해면 여유 **명령**으로 수정했다. 이 경로는 own-nav와
  관측 거리만 읽고 pitch-rate 하한만 올린다. 위치·속도·PN·추력·공력·핀
  한계는 변경하지 않았으며 기존 ESSM guard 함수/호출은 byte-exact다.

### TESTED

- 자연 Kh-35U(12 km, 500 m, 260 m/s) 2회 고정 시드가 20/20 검사를
  통과했다. MR-710 자연 탐지, owner-local AUTO, 실제 레일 이탈, 무선수정,
  3R90/SARH, 근접신관과 damage까지 이어졌다.
  - 1발: 16.897 m, `PROX_DETONATION_MISS`
  - 2발: 11.696 m, `PROX_DETONATION_KILL`
  두 독립 브라우저 장면의 전체 결과 서명은 정확히 같았다. 첫 탄의 신관
  작동과 비격추도 성공으로 바꾸지 않고 그대로 기록했다.
- 저고도 비행 gate는 실제 `updateMissile`/6DOF를 60 Hz로 실행했다.
  12/25/30 km × 200 m/5 km × 정지/250 m/s 접근의 12조건을 두 번 실행해
  비트 단위 결정성을 확인했고 `SEA_IMPACT`는 0건이었다. 200 m 6조건은
  모두 새 명령 guard를 실제 소비했다.
- 수정 전 대표 퇴행은 12 km/200 m 정지에서 7.15초, 25 km/200 m
  정지에서 5.75초 해면 충돌이었다. 수정 후 두 조건 모두 조기 해면 충돌이
  사라졌다.
- 최종 동결 SHA에서 정적 재구축 22/22, 런타임 계약 26/26, 렌더 자산
  8/8, 브라우저 수명주기·저장 18/18, 종말·신관 13/13, 유도 격리
  17/17, 저고도 비행 14/14를 통과했다.
- WebGL read-only 8/8과 동적 발사기·3R90 joint 13/13도 통과했으며
  렌더러의 시뮬 상태 쓰기는 0건이었다.
- DDG/CG paired 42/42, 기존 AK-630/MR-123 25/25, 자연 Harpoon 방어
  60/60을 통과했다. 구형 SOV_C 저장 suite와 SOV_B 센서 suite의 기능
  검사는 각각 31/31, 20/20 통과했다. 원시 report의 나머지 3건은
  `SOV_C` revision literal과 "무장 없음"을 요구하는 이전 단계 고정
  기대값으로, 기대값·허용오차를 바꾸지 않고 상속 부채로 기록했다.
- 전체 최종 실행 결과와 원본은 `evidence/final-suite/`를 권위로 삼는다.

### APPROVED

- 구형 Project 956에는 후기 9M38M1/9M317을 섞지 않은 초기 9M38 작업
  프로필을 사용한다.
- 중기 유도는 의사관성 + 관측 기반 무선수정, 종말은 3R90 조명 기반
  SARH/PN으로 모델링한다.
- 발사기당 24발, 약 12초 차탄 공급, 여섯 지시기 및 표적당 기본 2발을
  현재 게임 운용 정책으로 채택한다.
- 무선수정과 종말 조명을 하나의 3R90 예약으로 회계하는 것은
  `SIM_TUNED_RESOURCE_MODEL`이다. 공개자료가 증명한 장비 내부 구조라고
  주장하지 않는다.

### UNRESOLVED

- 25 km/200 m 정지 표적은 조기 해면 충돌 대신 최근접 440.9 m 후
  `LOW_SPEED`, 30 km/200 m 정지 표적은 최근접 4.77 km 후 `LOW_SPEED`다.
  접근 표적은 같은 거리에서 통과/기폭한다. 공개 25 km는 유리한 교전 조건의
  범위 앵커이므로 이 결과를 숨기거나 계수를 보상 조정하지 않았다.
- 200 m 자연 Kh-35U 비발사는 추적/분류 결함이 아니라 모델 기반 3R90
  저각 차폐다. 함수 정면 ±2도, 고각 0도 이하에서는 여섯 지시기 모두
  가려지고 +1도에서 Orekh 4가 열린다.
- Kh-32 stress는 전체 체인을 통과했으나 표적이 먼저 퇴장한 뒤 두 9M38이
  `LOW_SPEED`로 끝났다. 양성 완료 게이트가 아니라 진단 증거로 남긴다.
- 정밀 재장전 애니메이션, Moskit, AK-130, RBU/어뢰, Ka-27과 플레이어
  자함 선택은 SOV_D 범위 밖이다.

### RELEASE

`NOT RELEASED`. PR #83으로 제출했으며 main 병합, release, tag는 하지
않는다. 이 브랜치의 HTML과 두 ZIP은 검증 가능한 개인 프로젝트 개발
산출물이며, 최종 원격 readback과 PR 상태는 별도 receipt에 기록한다.

## 제원·출처 경계

| 항목 | 적용값/계약 | 근거 등급 |
|---|---|---|
| 초기형 질량·탄두 | 685 kg / 70 kg | `PUBLIC_TECHNICAL_EARLY_9M38` |
| 속도·교전 범위 | 약 850 m/s, 3.5–25 km(조건부 30 km) | `PUBLIC_TECHNICAL_EARLY_9M38` + 공개 2차 범위 |
| 교전 고도 | 약 25 m–18/20 km | 공개 기술 범위 |
| 길이·스팬 | 5.55 m, 0.702/0.860 m | `ANALOG_9M38M1`; 초기형 직접값 아님 |
| 기동 앵커 | 약 19 g | `PUBLIC_SECONDARY_TECHNICAL_RANGE` |
| 중기/종말 구조 | 의사관성·무선수정 + SARH/PN | `PUBLIC_SECONDARY_NAVAL` + `ANALOG_9M38M1` |
| 추력 분할·공력·서보·RF·EKF·신관 숫자 | 게임 물리 | `SIM_TUNED`; 사후 성공률 보상 금지 |
| 저고도 명령 회랑 | 공개 25 m 하한 + 기존 8 m 여유의 파생 명령 | `SIM_TUNED_COMMAND_ONLY` |

공개자료는 중기 무선수정 구조를 뒷받침하지만, 3R90 자체가 무선수정 송신기와
물리적으로 동일하다고 확정하지 않는다. 게임은 채널 과다할당 방지를 위해 한
예약 자원으로만 회계한다.

## 정보 권위

- cue, radio correction, alias, AUTO는 owner가 실제 수용한 관측 위치·속도·
  공분산·측정시각만 소비한다.
- truth는 RF 반사체, swept contact, 신관/피해와 사후 기록 경계에서만 쓴다.
- 렌더 메시와 렌더 joint는 비행, 차폐, 피격, 신관 계산에 되먹이지 않는다.
- 9M38 종말 유도에는 Kappa, Dynamic B4, APN, ZEM을 사용하지 않는다.

## 핵심 공개자료

1. JSC Kazan EDB “Soyuz” 기술사 — 초기 9M38/M-22 제원, 24발 드럼,
   단장 발사기와 발사 간격.
2. S. N. Yeltsin, *ЗРК «Бук». Ракета 9М38М1* — 후기형 의사관성,
   무선수정, SARH 절차. 수치는 `ANALOG_9M38M1`로만 사용.
3. Vasilin / Gurinovich, *Зенитные ракетные комплексы* — 약 15초
   이중모드 연소 교차확인.
4. Vestnik PVO M-22 Uragan, Weaponsystems.net, RussianShips — 함상 체계,
   장비·채널·배치 교차확인.
5. “BUK Missile System” by azlan, Sketchfab, CC BY 4.0 — 사용자 제공
   렌더 자산. 변환·축 교정 내역과 원본 해시는 자산 manifest에 보존한다.

상세 URL, 접근일, 직접값/유추값 분리는 [`SOURCES.md`](SOURCES.md)를 따른다.
