# SOV_D 검증 계획

## 1. 상태 표기

이 문서는 시험 설계다. 실제 증거 JSON이 생성되기 전에는 모든 항목이
`NOT_RUN`이며 PASS로 간주하지 않는다.

| 상태 | 의미 |
|---|---|
| `NOT_RUN` | 시험 설계만 존재 |
| `BLOCKED` | 필수 입력·환경·선행 게이트 부재 |
| `FAIL` | 실행했으나 계약 불일치 |
| `PASS` | 명령·입력·SHA·출력 증거가 보존된 실행 성공 |

## 2. D0 — 정적·자산·기하

- 기준 SOV_C HTML과 압축 main JS SHA 고정
- builder 두 번 실행 시 byte-identical HTML
- packed main 이외 HTML byte 변화 0
- JS `node --check`
- 9M38 프로필에 초기형 직접값과 M1 유추값 provenance 분리
- SM-2/Kappa/B4/APN/ZEM 프로필 값 참조 0
- GLB 변환 뒤 전장 `5.550 m ±1 mm`, 방향축 dot `>0.999`
- 두 9M38 인스턴스의 geometry/material 객체 공유
- 한 인스턴스 제거 후 다른 인스턴스 자산 유효
- 8개 기하 소스의 1° 마스크 두 번 생성 byte-identical
- 3R90 Orekh/OP-3 6개 독립 결과, 강제 좌우 대칭 0
- 발사기 clear 셀은 원 BVH에서 9개 swept ray 전부 clear
- 마스크 누락·해시 불일치·범위 밖 query는 fail-closed

## 3. D1 — 발사기·재고·저장

발사기별로 다음을 독립 시험한다.

1. 초기 `ready=1, magazine=23`, 함 전체 48발.
2. 발사 직후 해당 레일탄만 1발 감소.
3. 약 12초 안에 상태가 순서대로 진행하고 차탄 1발만 READY.
4. 재장전 중 추가 명령은 이중 소비 없이 HOLD 또는 반대 발사기로 배정.
5. 두 발사기 동시 동작 시 timer·탄번호·RNG 간섭 0.
6. 마지막 탄 뒤 무한 재장전/음수 재고/slot 압축 0.
7. 발사기·탄고·전원·침수 손상별 정확한 거부 사유.
8. 중간 상태 save/load round-trip 후 남은 시간·재고 동일.
9. reset/retire 후 queue·채널·timer 잔존 0.

배속 1/8/16/64에서 동일 fixed tick까지 진행한 상태 해시는 동일해야 한다.

## 4. D2 — 3R90 Orekh/OP-3와 무선수정

- 3R90 Orekh/OP-3 1..6 각각 exact equipment EMCON, 손상, 전원, 차폐 적용
- 여섯 서로 다른 표적은 각 채널 배정, 7번째 표적은 HOLD
- 같은 표적 기본 2발 지원, 3번째는 현재 policy에 따라 명시적으로 HOLD
- 종료/소실/자폭 시 해당 미사일·표적 reference count만 해제
- 한 3R90 Orekh/OP-3 차단이 다른 장비의 허용 상태로 우회되지 않음
- body 방위가 같으면 함 회두 전후 차폐 결과 동일
- 무선수정 패킷의 필드는 익명 위치·속도·공분산·측정시각뿐
- 실제 entity/truth ID, 숨은 위치, 렌더 객체 reference 0
- stale/missing/large-covariance 관측의 정의된 거부·coast 동작
- 발사 후 유효 패킷이 fixed tick에서만 소비되고 반복 실행 byte-identical

## 5. D3 — 비행·SARH·신관

### 5.1 유도 전환

- 발사 전 cue → `PSEUDO_INERTIAL_RC`
- 유효 무선수정이 trajectory를 바꾸되 truth 보정은 0
- SARH capture 전 PN authority 0
- 빔·도플러·거리·SNR·짐벌 gate를 통과한 에코가 확인 dwell을 채운 뒤에만
  `SARH_TRACK`
- capture 확인 시점을 고정 거리나 고정 시간으로 만들지 않음
- 조명 상실 → bounded coast/reacquire → 기존 종료 사유
- PN-only 정적 확인: 9M38 경로에서 Kappa/B4/APN/ZEM 호출 0

### 5.2 물리 앵커

- 발사 질량, 연소 종료 질량, 이중모드 전환, 약 15초 연소 기록
- 공개 속도·19 g·사거리·고도 범위와 진단 결과 비교
- 최소/최대 범위 밖은 억지 계수 조정 없이 실패 사유 기록
- 30 m/200 m/1 km/10 km/18 km 표적과 접근·횡단·이탈 조건
- 해면 충돌, 에너지 소진, 채널/조명 상실을 별도 종료 사유로 기록

### 5.3 신관·피해

- 결정적 신호 누적, 빔·거리·RCS·상대속도·해면 clutter 반영
- 60 Hz 틱 횟수 자체로 탐지가 유리해지지 않음
- 기존 CPA 처리 지연·파편 비행·Pk 파이프라인 사용
- 70 kg M22 파편 프로필이 SM-2/ESSM profile과 분리
- 같은 입력 신호 이력은 같은 탐지 시각과 결과
- 실제 명중/근접기폭/비명중/해면 충돌 각각 수명주기 누수 0

## 6. D4 — 자연 방어 시나리오

계약 fixture는 채널·유도 단위시험에만 사용한다. 완료 판정은 실제 ASM을
물리적으로 생성하고 자연 센서 관측 → 트랙 → 방어 결정 → 발사 → 종말까지
진행한다.

| 공격 | 조건 | 관찰값 |
|---|---|---|
| Harpoon | 단발, 정면/측면 | 탐지·3R90 배정·9M38 결과·AK-630 fallback |
| Kh-35U | 1/2/6발, 교차 방위 | 채널·살보·유출·CIWS 결과 |
| Kh-32 | 고고도/급강하 | 유도 전환·에너지·최종 결과 |
| 포화 | 6/7/12/13표적 | 6표적 채널, HOLD 시간, 부당한 방어 중단 여부 |

각 시나리오는 M-22 정상, 3R90 exact EMCON, 탐색레이더 silent, 3R90 손상,
발사기 손상과 탄 고갈 대조군을 둔다. `HP`만으로 합격하지 않고 격추, 유출,
피격 회차, 침수, 탄약, 채널·트랙 상태를 기록한다.

## 7. D5 — 렌더와 UI

- 함수 `shtilf`, 함미 `shtila` yaw/pitch가 fixed-step snapshot과 일치
- 함수/함미 레일 장전탄 축과 위치, 벽·포좌 간섭 검사
- 발사 tick에 레일탄과 비행탄 중복 표시 0
- 탄고 46발을 개별 렌더하지 않음
- 3R90 Orekh/OP-3 6기는 yaw만 표시; 없는 pitch joint를 생성하지 않음
- 비행탄 plume·smoke·motor phase는 시뮬 상태를 읽음
- 렌더 전후 전투 snapshot, RNG, tick 변화 0
- 2D/3D 표시와 탄약·채널·상태 UI 일치
- CC BY 4.0 크레딧과 자산 변경 이력 노출

## 8. D6 — 회귀와 실행 순서

후보가 안정될 때까지 D0–D5의 좁은 시험만 반복한다. 최종 광역 회귀는 한 번만
실행한다.

1. 모든 fixture와 sparse-checkout 입력 존재 preflight
2. D0 정적/자산/기하
3. D1 발사기/저장
4. D2 채널/무선수정/EMCON
5. D3 비행/SARH/신관
6. D4 자연전투
7. D5 WebGL/read-only
8. SOV_C paired 회귀
9. DDG/CG 도메인·UI·헬기·하푼·ISAR·EMCON·저장·배속
10. 무표적 120초 truth hash와 자연전투 회귀

기존 SOV_C의 “공격무장 0” 기대값은 SOV_D에서 의도적으로 바뀐다. 이를 시험
완화로 숨기지 않고, SOV_C에는 기존 기대를 유지하고 SOV_D에는 M-22 48발과
비-VLS inventory를 검증하는 version-aware 기대값을 둔다.

## 9. 결과 파일 최소 계약

각 실행 증거에는 다음을 포함한다.

```json
{
  "schema": "AEGIS_SOV_D_*_1",
  "status": "PASS | FAIL | NOT_RUN | BLOCKED",
  "candidateHtmlSha256": "...",
  "candidateJavascriptSha256": "...",
  "commands": [],
  "startedAtUtc": "...",
  "wallS": 0,
  "checks": {},
  "failures": [],
  "inheritedDebt": []
}
```

실행하지 않은 항목, 간접 fixture만 사용한 항목과 브라우저/WebGL을 생략한 항목은
각각 명시한다.
