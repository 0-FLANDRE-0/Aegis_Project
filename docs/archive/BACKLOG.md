# 백로그

## U3에서 완료

- **일반 추적 covariance basket 보정 — 완료**
  - 제거 대상은 기존 4 km 상한뿐이며, pre-U3의 250 m 하한은 `LEGACY_HARPOON_NATIVE_250M_FLOOR`로 복구했다.
  - 실제 레이더 트랙 발사에서 250 m와 4,800 m가 cueHandoff·시커·보호 판정까지 전달되고, 실제 stale 코스팅 트랙이 상위 게이트에서 거부됨을 확인했다.
- **수동 RF 방사원 선택을 우도 기준으로 바꾸기 — 완료**
  - 지금은 게이트 거리(d²)가 가장 작은 방사원을 고른다. 이러면 σ가 큰(흐릿한) S대역 SPY가 오히려 유리해진다.
  - 근거: CUE_A-1에서 Kh-35U 방위 오차가 ALL_ON(SPY 선택) 1.19°, SPY_OFF(SPQ-9B 선택) 0.39°
  - 적용: 기존 gate 뒤 `d² + ln|S|` 최소, 관측값 동점 순서. truth/RNG 사용 0
- **ENV_D 무결성 메타데이터는 해당 단계 안에서 갱신한다.** 광역 회귀 뒤 제품을 고치는 일이 C와 CUE_A-1에서 두 번 반복됐다.

## U3 이후

- **SOV_B — 구현·검증 완료/누적 PR 후보**: 초기 Project 956의 MR-710/Top Steer를 자연 RF·TRACK-B/EKF·EMCON·피탐·손상·저장·3D 회전에 연결했다. 후속 SOV_C(AK-630/MR-123)와 SOV_D(M-22/초기형 9M38)도 구현 완료 후보이며, 남은 소브레멘니 작업은 Moskit/AK-130/RBU·어뢰/Ka-27/정밀 재장전 표현/SOV 자함화로 분리한다.
- **SEEKER_UNIFY_U4 — 구현·검증·병합 완료**: SARH bistatic, RAM passive RF/IR과 공통 association/state를 A/B/C로 ACTIVE 전환했다. PR #76은 merge commit `82617839`로 main에 병합됐다. 기존 U5/U6은 B/C에 흡수했고 `CONFIRMED_ONLY` 성능은 계속 UNVERIFIED다.
- **HP_A — 구현·검증·병합 완료**: survival/mission/display HP 권위를 분리하고 stored HP 권위를 제거했다. invalid authority use 6→0, 제한 게이트와 one-shot 광역을 마쳤고 PR #77은 merge commit `78b01165`로 main에 병합됐다.
- **SEEKER_CLOSE_A — 제품 비변경 종료·병합 완료**: HP_A exact 제품에서 보정된 19발 원인 분류, 구조화 기만체/방어/EMCON 증거, DDG/CG·배속·결정성·Harpoon·Kh-32 경계를 점검했다. PR #78은 merge commit `d5f43c5a`로 병합됐고 제품·release/tag 변화는 없다.
- **INTEGRATION_BASELINE_A — 완료/병합**: 방어 소유권과 호출 경계를 동결하고 읽기 전용 입력/advisory 명령 포트를 기존 H1 결과에 exact 연결했다. PR #79는 `main@68911e39`에 병합됐다.
- **DEFENSE_OODA_A — 구현·검증 완료/PR #80 제출 후보**: owner-local fixed-step OODA 처리량·슬롯·대기열·지연·우선순위·native 상한 이하 살보를 DDG/CG 공통 엔진으로 ACTIVE 전환했다. 자연 센서 종말 대조군 PASS, fallback/truth/RNG/권위 우회 0이다. 광역 paired raid 8개 raw 차이는 단발 진단 측정과 동결 서비스 지연 뒤 native FCS 품질 차단이며 원시 FAIL을 보존했다.
- **EMITTER_A — 완료/병합**: `electronicPhysicalEmittersF`의 DDG/CG 함종별 하드코딩을 ShipProfile 선언형 장비 등록과 공통 ShipRuntime 어댑터로 이전했다. SOV는 기존 메타데이터만 비활성 등록했다. PR #73은 사용자 결정으로 `main@3dbe3b84`에 병합됐으며 release/tag는 없다.
- **EMCON_B — 완료, PR #74 병합**: V2 global hard-off, 함종 중립 consumer→equipment 바인딩, 범주·장비 통제, exact emitter/own·NPC sensor/ECM gate, profile UI, network/save lifecycle과 기존 lock 14건을 완료했다. 통신 EMCON은 별도 정책으로 유지한다.
- **경로점 prior 불확실성**: U3는 기존 4 km `ROUTE_PLAN_PRIOR`를 유지했다. 관측으로 위장하지 않는 신규 계획 불확실성 모델은 별도 설계한다.
- **U3 paired raw 4건**: DDG/CG raid의 combat RNG/observer exact-state. D ACTIVE 정책 변화로 원인 분리됐으나 원본 expectation은 갱신하지 않았다.

## 별도 조사

- **Kh-32 60 km 역사적 0/20 재조사**: C·CUE_A-1에서는 0/20이었고 보정 전 함정을 17~25 km 지나쳤다. SEEKER_CLOSE_A의 현재 제품 고정 2시드는 DDG 1 hit / CG 1 miss였고 둘 다 SHIP 연관·TRACK에 도달했다. DDG는 29회 `ACQUIRE -> SEARCH` 뒤 명중했다. 두 시드는 통계 대체값이 아니므로 fixture·최소 사거리·SEARCH/ACQUIRE 반복을 별도 조사하며 공통 상태 계수를 조정하지 않는다.

## 적 항공기 재제작 때 (`DESIGN_NOTES.md` 참고)

- 발사 cue에 공분산과 정보 시각 넘기기
- 바구니 하한 `max(1200 m, 0.12R)` 재검토
- 발사 전 트랙 나이 미반영, 발사 측 트랙 속도 배관

## 보류

- **SOV_D 장거리 정지 표적 잔여 진단**: 초기 `9M38` 작업 프로필과 3R90/OP-3 6기, MS-196/3S90 2기, 관측 기반 무선수정+SARH/PN 계약은 확정·구현했다. 다만 25 km/200 m 정지 표적은 440.9 m, 30 km/200 m 정지 표적은 4.77 km 최근접 뒤 `LOW_SPEED`다. 조기 해면 충돌 수정과 분리해 보존하며 성공률 보상 튜닝을 하지 않는다.
- ASM 부엽 바닥 0.08 값 자체 검토 (C에서 값 유지, 제안만 허용)
- `CONFIRMED_ONLY` 성능 수치는 UNVERIFIED (MAX_THREAT만 시험하기로 결정)
- **통신 EMCON**: radar master/category silence와 별도다. Hawklink/Link 송신 통제를 새 정책으로 설계한다.
- **FIRE_CONTROL registry**: 현재 활성 SPG-62 장비가 없어 EMCON_B는 계약/비활성 UI만 제공한다. 물리 등록·RF·ESM 연계는 별도 단계가 필요하다.
- **SOV Mineral/Band Stand 수동 어댑터·Moskit 표적지시**: ESM_A의 공통 raw measurement/localizer/UI/cue 포트가 완료된 뒤 소브레멘니 센서·무장 단계에서 연결한다. ESM_A에서는 SOV receiver/EW/weapon capability를 활성화하지 않는다.
- **물리 선체 절단/종강도 즉시상실 규칙**: HP 숫자나 종합 손상도에서 임의 임계값을 만들지 않는다. 명시적 구조파괴 근거와 별도 사용자 결정이 필요하다.
- **외부 save 편집 cross-field 정책**: HP_A는 survival snapshot을 물리 권위로 복원한다. 외부 도구가 flood/module만 바꾸고 survival을 갱신하지 않는 경우를 거부할지 재계산할지 별도 codec 정책이 필요하다.
- **HP_A 상속 하네스 pin**: U4 대표 장면 스크립트가 U4 bytes/SHA를 자체 고정해 HP_A 광역에서 브라우저 전에 중단됐다. pin-only 단일 복구는 19/19이나, 다음 기준선에서는 candidate manifest를 읽도록 일반화한다.
- **U4 raw harness assertions**: 최종 1회 광역의 U4 장면 raw 4건은 제품 실패가 아니라 post-terminal batch step·역전된 64× inequality·unopened ESM body text 조건의 하네스 결함이다. 원시 FAIL과 오프라인 리뷰를 함께 보존했으며 다음 실행부터 수정된 predicate를 쓴다.
- **광역 Chromium runner 메모리 부채**: APS-153/ISAR/legacy EMCON/Harpoon의 큰 기존 진단 modal·journal 경로가 제한 환경에서 assertion 전 `Target crashed`를 낸다. 제품 판정과 분리해 runner를 경량화한다.
- **SOV/UI 기존 fixture 부채**: EMITTER_A와 EMCON_B 양쪽에서 SOV deployment의 `selectedSOV/creditVisible`, UI의 `nativeHold/feedReject` 및 832.CG.PIP covered-point가 동일하게 재현된다.

## 기존 회귀 부채 (면제하지 않음)

- `#lockBtn` 14건은 EMCON_B에서 실제 Chromium 14/14로 해소했다. MAP_E가 visible node를 의도적으로 퇴역시킨 selector 부채였으며 제품 native listener는 유지됐다.
- `CIWS_SEED_419025_FAIL`
- `CG_VS_FRIENDLY_PAIRED_OBSERVER_DELTA_2`
- Actions 고정 WIP12D `ciws-b1-closure` 배속 결정성: 같은 360 fixed step에서 1x 42발, 8x/16x 47발. U3 제품 경로는 아니며 기대값/허용오차를 바꾸지 않았다.
- Actions PR merge-ref checkout 시간 제한: `residual-overpenetration-wip12d-contract` 5분, `ciws-b3-damage` 12분에서 테스트 진입 전 취소. Playwright 1.55 설치 호환 문제와는 별개다.
