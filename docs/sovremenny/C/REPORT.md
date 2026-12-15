# SOV_C 구현·검증 최종 보고서

## 1. 상태 요약

| 상태 | 판정 |
|---|---|
| `IMPLEMENTED` | AK-630M 4기, MR-123 2기, MR-710 cue, fixed-step RF/local file/탄도/피해, 1° 차폐, EMCON·손상, read-only 3D |
| `TESTED` | 최종 제한 suite PASS: 정적 22/22, 장비 25/25, lifecycle 32/32, 자연전투 60/60, WebGL 8/8, DDG/CG legacy 비교 |
| `APPROVED` | 사용자가 승인한 SOV_C 근접방어 범위와 외부 지시기 구조. PR #82 제출 완료, 병합/release 승인은 별도 |
| `UNRESOLVED` | 이 단계에서 제외한 공격 무장·광학 예비 통제·재장전, MAX_THREAT 광역 회귀와 실제 휴대폰 GPU 성능 |
| `RELEASE` | **아님**. PR #82는 OPEN이며 병합/release/tag는 수행하지 않음 |

작성 시점 작업 브랜치는 `sovremenny-ciws-c`, 기반 commit은
`cecab86439e2992b180f47210885dfdc5c64f493`이다. 제품 artifact commit은
`e269139443da05d78706d50f3cc2e133c0caa4c2`이며, PR #82는
`sovremenny-ciws-c -> sovremenny-sensor-b`로 제출했다.

## 2. 기준과 변경 범위

기준 제품은 `Aegis_SIM_v48_WIP_SOV_B.html`이다.

| 항목 | SOV_B | 현재 SOV_C 후보 |
|---|---:|---:|
| HTML bytes | 22,233,567 | 22,258,087 |
| HTML SHA-256 | `8b66c1da1b297e996d3cde9d4463e9a3f9862163897aa6d741e8c0477a93540e` | `46790e9d4677eb8980f1a86ff7525d0807ff072a1ab2537ac710395c3789bd33` |
| packed JS SHA-256 | `bc9131204cc7ff8c2f1019e24b1848c25f46028b5642aa4b3f3aaec6f2071df3` | `797e34f1da5c6dcef6ab8bbbfccf0b79e1c75b2d48eaa6ebf052604873a99720` |

builder는 baseline HTML과 packed JS를 모두 pin하고 10개 exact anchor가 각각
한 번일 때만 패치한다. packed main 이외 HTML 바이트는 바꾸지 않는다. 새
SOV runtime 외 기존 protected core 함수 10개의 해시는 같았고, 의도적으로
바뀐 기존 함수는 다음 6개뿐이었다.

- `makeSovProfileA`
- `createProfileCloseInRuntimeA`
- `prepareWeaponsD`
- `stepWeaponsD`
- `physicalShipRenderStateB`
- `sovGeometryA`

## 3. 실제 구현

### 3.1 프로필과 장비

- profile revision: `SOV_C_AK630_MR123_1`
- AK-630M: 좌·우현 전/후 4기, 각 ready 2,000발
- MR-123: 좌·우현 2기, 각 1표적 채널, 같은 현 2포좌에 측정 제공
- AK-630 emitter: 0, integral radar: 0
- MR-123 physical `FIRE_CONTROL` emitter: 2
- SOV 공격 무장 인벤토리: 계속 0
- 수동 MODE/VLS/Harpoon/주포/AK-630 공격 명령: 계속 fail-closed

### 3.2 센서와 사격 흐름

```text
native MR-710 observed track
  -> 익명 cue 후보(관측 나이/분류/운동/CPA/현별 차폐)
  -> MR-123 선회·settle
  -> 20 Hz RF echo 측정 + 결정적 잡음/Pd
  -> 0.75 s local file 확인
  -> fresh file(<=0.30 s)
  -> 포좌별 동일 물리 탄도해/서보/차폐
  -> 5,000 rpm burst
  -> 기존 swept hit + WIP112 부품/관통 + ASM 구조 피해
```

공개 프로필과 비공개 게임 수치는 `DESIGN.md`에 분리했다. 핵심 공개 채택값은
900 m/s, 0.39 kg, 5,000 rpm, 포좌당 2,000발, -12°..+88°, 50/70°/s,
4 km 자동 교전거리다. 분산 0.0018 rad, Cd 0.31, 서보 가속도, 180 m
최소거리, 피해식과 MR-123 12.5 km 소형 ASM 기준거리/빔/오차/반응은 전부
`SIM_TUNED_NOT_REAL_EQUIPMENT_SPEC`이다.

### 3.3 차폐와 렌더

- 48,925 exact source triangles / 81 mesh batches에서 오프라인 생성
- 1° 방위·고각, source당 39,960셀, source 6개
- 1셀 3×3 보수 팽창, 4개 둘러싼 셀이 모두 clear일 때만 허용
- 누락/손상 lookup fail-closed, renderer read 금지
- 13개 Fregat/MR-123/AK-630 joint가 원본 source axis로 움직임
- WebGL 반복 render 전후 operational mutation fingerprint 동일

### 3.4 구현 중 확인해 고친 결함

- 최초 탄도해는 반복마다 aim을 direct LOS로 되돌려 낙하·횡방향 잔차가
  포 명령에 반영되지 않았다. 실제 projectile 적분과 같은 경로의 3차원
  잔차를 aim vector에 되먹이도록 수정했다. 포구속도·항력·분산은 바꾸지
  않았다.
- 30 mm 접촉이 공통 ASM 부품 피해 체계와 분리돼 있던 경로를 WIP112
  hitbox/관통/부품 피해와 연결했다. `DESIGN.md`에 게임식과 SIM_TUNED 배율을
  공개했으며 이를 실장 성능으로 주장하지 않는다.
- engagement reset이 기존 포좌 객체의 사격·서보 transient를 남기던 결함을
  수정했다. ammo/reload timer는 보존하고 자세, firing/tracking, burst,
  solution과 shot/hit counters만 초기화한다. 저장 schema는 바꾸지 않았다.

## 4. 검증 결과

### 4.1 실행된 게이트

| 게이트 | 결과 | 세부 |
|---|---:|---|
| 정적/build | PASS | 22/22, deterministic exact rebuild, packed-main 외 byte 불변, protected core exact |
| 1° runtime mask `--check` | PASS | 42,973 bytes, 6 source, source당 4,995 bytes |
| CIWS 계약 | PASS | 25/25, seed `1831565813` |
| 저장·복원·리셋 | PASS | 32/32, 잘못된 import zero-mutation 포함 |
| 실제 SwiftShader WebGL | PASS | 8/8, 99 draw calls, 91,437 triangles, GL error 0 |
| 자연 CG Harpoon 방어 | PASS | 60/60, 양현 `STRUCT_FAIL`, impact 0, silent 대조군 impact 1 |
| 제한 DDG/CG paired 회귀 | PASS | DDG/CG × idle/raid/damaged baseline 비교 실패 0 |
| 최종 제한 suite | PASS | 405.344 s, 필수 6 gate + visual |
| MAX_THREAT 광역 회귀/폰 성능 | 미실행 | SOV_C 제한 게이트 정책의 범위 밖 |

CIWS 계약 시험은 장비 수·배선, emitter 분리, 외부 지시, 공격 API 폐쇄,
개별 MR-123 override, master EMCON, 재개, 현별 지시기 손상과 core/page fault를
확인했다. lifecycle 시험은 기존 저장 schema 안의 ammo/reload timer,
MR-123/포좌 손상과 EMCON, full load, engagement/session reset, 잘못된 import
거부를 확인했다. WebGL 시험은 1400×900 SwiftShader에서 source hierarchy,
quaternion, GL health와 read-only 계약을 확인한 것이며 실제 휴대폰 GPU
성능 수치는 아니다.

### 4.2 자연 하푼 결과

시험은 CG-52의 실제 관측 surface track을 운용자가 HOSTILE로 지정하고,
정식 RGM-84D 하푼 경로로 12 km에서 발사한다. 트랙·센서 측정·명중·종말을
주입하지 않았다. seed는 `1831565813`, fixed tick은 60 Hz다.

| 장면 | MR-710 cue | MR-123 첫 수락 | AK-630 첫 사격 | 첫 탄 접촉 | 포좌별 발사/접촉 | 최종 결과 |
|---|---:|---:|---:|---:|---|---|
| 좌현 | tick 360 | 1,500 | 2,460 | 2,940 | PF 377/3, PA 84/0 | 세 번째 접촉, 52.133 s `STRUCT_FAIL`, impact 0 |
| 좌현 반복 | 360 | 1,500 | 2,460 | 2,940 | PF 377/3, PA 84/0 | 좌현과 exact deterministic |
| 우현 | 360 | 1,500 | 2,220 | 3,060 | SF 131/0, SA 125/3 | 세 번째 접촉, 53.850 s `STRUCT_FAIL`, impact 0 |
| 좌현 MR-123 silent | 360 | 없음 | 없음 | 없음 | 0/0 | 하푼 함정 명중 |
| MR-710 silent | 없음 | 없음 | 없음 | 없음 | 0/0 | 하푼 함정 명중 |

활성 좌현은 `DAMAGED`, `DAMAGED`, `STRUCT_FAIL`; 우현도 같은 3회 결과로
종료됐다. after-action journal은 각각 `LOST / AK630_STRUCTURAL_FAILURE`를
기록했고 함정 impact는 0이었다. MR-123 또는 MR-710 silent 대조군은 AK-630
발사 0이며 56.3667 s에 `HIT / NAVAL_CONTACT`와 impact 1을 기록했다. 활성
좌·우현 모두 반대 현 포좌는 발사하지 않았다. MR-710 화면의 하푼 본체/분리
booster는 최대 두 파일로 제한됐고 두 파일의 운동은 서로 달랐다. 공개 SOV_C
snapshot에 truth reference는 없었으며 synthetic sensor source도 없었다.

## 5. 불변성과 정보 비누수

- `trackEkfPredict`, `trackEkfUpdateRadar`, 공통 RF echo field,
  `radarHorizonKm`, EMCON decision, network, attack/OODA, intercept Pk/결과
  함수 해시가 SOV_B와 같았다.
- 공개 snapshot은 `truthFieldsExposed:false`이며 entity/object reference를
  내보내지 않는다.
- MR-123 RF 프런트엔드가 물리 반사체를 읽는 것과, 소비자 local file에
  truth ID를 전달하는 것을 분리했다.
- 3D renderer는 표시 snapshot만 읽고 simulation fingerprint를 바꾸지 않았다.
- AK-630 종말 결과의 truth 사용은 사후 `AFTER_ACTION_TRUTH` 기록뿐이다.

## 6. 현재 artifact 수령값

다음은 **최종 고정 후보와 그 후보에서 한 번 실행한 suite 파일에서 직접 읽은
값**이다. 임시 표기가 아닌 실측 수령값이다. 이후 runtime, 제품 또는 evidence를 다시
생성하면 이 수령값은 더 이상 그 산출물의 증거가 아니다.

| 파일/입력 | bytes | SHA-256 |
|---|---:|---|
| `Aegis_SIM_v48_WIP_SOV_C.html` | 22,258,087 | `46790e9d4677eb8980f1a86ff7525d0807ff072a1ab2537ac710395c3789bd33` |
| `docs/sovremenny/C/sov_c_runtime.js` raw file | 37,696 | `db7c735e211a432e410fac038ea8d046cf43e9aebc43f75098d9cbdbeece964a` |
| runtime builder input(`rstrip`) | 37,695 | `5824ec502b6e325d504ce2fc60b72b8670e285fcfc35dd6ac5dfc8e684a49685` |
| `docs/sovremenny/C/runtime-mask.json` | 42,973 | `f37ee0eebb0b91bcc4afc33e074d31f9c133152dfae90ab3d1baeadcc397d341` |
| canonical mask payload | — | `ab47bde6d9e19a0b3221e838a6496f8d55446eb3d283055c5dfdfc579b21e99e` |
| `evidence/final-suite/SUMMARY.json` | 5,676 | `3238be7d3a1e64dec34e6ba119efd6922db238ff562410c40cdaba8c77cb40d3` |
| `evidence/final-suite/static/static.json` | 7,617 | `ab6c0242093dc99c292ba8a036eabbfc0a87c98866f39f0aade93a1f1ca0cb86` |
| `evidence/final-suite/ciws/ciws.json` | 418,916 | `284d28f0a8bd22dbea875290739a0cbb79c38157bf1c9e4688cdbc409d96cecd` |
| `evidence/final-suite/lifecycle/lifecycle.json` | 31,391 | `8484294d8dd7b914a67b7219e706b20cc441062977f9e07218a532a59f7667af` |
| `evidence/final-suite/combat/combat.json` | 3,817,721 | `a421f96d82269cef70d074fd426d78d0403fc1419475f2bf57f7fdcb39b33716` |
| `evidence/final-suite/visual/visual.json` | 9,713 | `9dad340ef45569df49833c43347a56c9e85e14b5afdcdbde8b0a6de4dcdcbda2` |
| `evidence/final-suite/visual/sov-c-webgl-pc.png` | 905,842 | `095077b1a91efd3f4e6dc0a1cfacdaae5b70877589476c26649a73192832f6c3` |

builder가 기록한 runtime+canonical-mask bundle SHA-256은
`603348fe6ba89ff001370671dddefcfcf22e5fd73ebf59ab1205ea8edac2d12e`다.

### 6.1 원격 제출 확인

- artifact commit `e269139443da05d78706d50f3cc2e133c0caa4c2`의 Git blob과
  `raw.githubusercontent.com` 전체 응답을 각각 읽어 HTML·실행 ZIP·보고서
  ZIP의 bytes/SHA가 당시 로컬 제출값과 exact임을 확인했다.
- PR #82의 첫 current-candidate Actions run `49506797943`, job
  `152410909885`는 14분 36초에 SUCCESS했다. manifest, exact rebuild,
  static audit, disposable diagnostic, 최종 제한 Chromium gate와 evidence
  upload가 모두 통과했다. artifact id는 `16863387843`, artifact SHA-256은
  `6b0156c4200359432cbf1e3d96660c3d38fdc7c7b885cb487a4e6da5215f1edb`다.
- 이 closure 문서 편집은 제품 HTML과 게임 코드를 바꾸지 않는다. 최종
  보고서 ZIP 값은 루트 `PACKAGE_CHECKSUMS_v48_WIP_SOV_C.txt`를 권위로 한다.

## 7. 제외 범위와 후속 제출 절차

### 제출 상태와 남은 사용자 결정

- manifest/checksum, 원격 bytes/SHA readback, PR #82 생성과 첫 Actions SUCCESS 완료
- PR #82 병합 여부와 이후 release/tag 여부는 사용자 결정

### 이 단계에서 의도적으로 하지 않은 것

- M-22/9M38, MR-90, Moskit, AK-130, RBU, 어뢰, EW, Ka-27
- MR-123 광학 예비 통제와 실제 파형/PRF/ECCM
- 함내 예비탄에서 AK-630으로 재장전하는 애니메이션/상태기계
- SOV 자함 선택과 공격 AI
- 실제 모바일 GPU 성능 계측

이 문서 편집 자체는 게임 코드, 제품 HTML 또는 검증 JSON을 수정하거나
시험을 재실행하지 않았다.
