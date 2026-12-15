# SOV_C 구현 계약 — AK-630M / MR-123 Vympel 근접방어

## 1. 상태와 범위

SOV_C는 SOV_B의 초기형 Project 956 NPC 프로필에 다음 장비만 활성화한
누적 단계다.

- AK-630M 30 mm 포좌 4기
- MR-123 Vympel(Bass Tilt) 사격통제 지시기 2기
- SOV_B의 MR-710 Fregat-MA 탐색레이더에서 MR-123으로 이어지는 cue
- 포좌별 점질량 탄도, 차폐, 탄약, 손상과 3D 가동 표시

프로필 revision은 `SOV_C_AK630_MR123_1`, 공개 진단 스키마는
`AEGIS_SOV_C_AK630_MR123_1`이다. 소브레멘니는 계속 NPC 전용이며 공격
무장은 없다. M-22 Uragan/9M38, MR-90, Moskit, AK-130, RBU, 어뢰, EW,
Ka-27과 M-22 장전 애니메이션은 이 단계에서 활성화하지 않는다.

## 2. 권위와 정보 경계

1. 전투 권위는 `SIM_FIXED_DT`의 fixed-step 상태다.
2. 3D는 `AEGIS_SOV_C_RENDER_SNAPSHOT_1`을 읽는 표시 계층이다. 렌더 메시,
   raycast 또는 프레임 상태를 전투 판정에 되먹이지 않는다.
3. MR-710 cue는 기존 함정 track manager의 관측 트랙만 쓴다. MR-123의 RF
   반사체 열거는 센서 프런트엔드 안에서만 수행하며, 출력은 거리·방위·고각
   잡음 측정이다. local file과 공개 snapshot에 표적 entity/truth 참조를
   넣지 않는다.
4. 센서 난수와 탄 분산/피해 난수는 `BATTLESPACE_SEED + 함정 + 장비`에서
   분리한 결정적 스트림을 쓴다.
5. 물리 RF 프런트엔드는 장면의 실제 반사체를 읽을 수 있지만, 그 경계 밖의
   추적·지시·사격 소비자에는 측정값만 전달한다. 실제 표적 truth를 직접 쓰는
   다른 경로는 기존 swept 충돌과 사후 피해/종말 기록
   (`AFTER_ACTION_TRUTH`)뿐이다.
6. 기존 track identity, EMCON_B, 함정 피해와 공격 API를 우회하지 않는다.

## 3. 장비 구조와 배선

AK-630M 포좌 자체에는 탐색·추적 레이더나 물리 emitter가 없다. 실제 RF
방사 장비로 등록되는 것은 MR-123 두 기뿐이다.

```text
AK630M_30MM_C
  sensorArchitecture       = EXTERNAL_DIRECTOR
  integralSearchRadar      = false
  integralTrackingRadar    = false
  physicalEmitter          = false

MR123_VYMPEL_C
  category                 = FIRE_CONTROL
  physicalEmitter          = true
  channelCapacity          = 1 target
  pairedMountCapacity      = 2 mounts on one solution
```

| 지시기 | RF 원점 / pitch 피벗 `(x,y,z)m` | 연결 포좌 | 근거 |
|---|---:|---|---|
| `MR123_PORT` | `(5.91648,-3.06897,18.22980)` | `AK630_PF`, `AK630_PA` | 공개 체계 용량 + `MODEL_LAYOUT_INFERENCE` |
| `MR123_STARBOARD` | `(5.91648,3.07589,18.22980)` | `AK630_SF`, `AK630_SA` | 공개 체계 용량 + `MODEL_LAYOUT_INFERENCE` |

| 포좌 | pitch 피벗 `(x,y,z)m` | 초기 휴지 방위 |
|---|---:|---:|
| `AK630_PF` | `(21.79011,-3.55963,11.94681)` | -86.53° |
| `AK630_PA` | `(-24.97148,-7.52476,10.41949)` | -86.53° |
| `AK630_SF` | `(21.76919,3.58685,11.94206)` | +93.24° |
| `AK630_SA` | `(-25.01330,7.57057,10.41949)` | +93.24° |

한 현의 두 포좌는 같은 MR-123 local file을 공유하지만 포좌 위치, 서보,
탄도해와 차폐는 각각 계산한다. 지시기 하나가 서로 다른 두 표적을 동시에
통제하지 않는다.

## 4. 구현 수치 동결

### 4.1 AK-630M

| 항목 | 공개 자료 범위·값 | 게임 채택값 | provenance |
|---|---:|---:|---|
| 구경 | 30 mm | 0.030 m | `PUBLIC_SPEC` |
| 발사율 | 4,000–5,000 rpm | 5,000 rpm | `PUBLIC_SPEC_ROSOBORONEXPORT_AK630M` |
| 준비탄 | 포좌당 2,000발 | 포좌당 2,000발 | `PUBLIC_SPEC_ROSOBORONEXPORT_AK630M` |
| 탄체 질량 | 0.39 kg | 0.390 kg | `PUBLIC_SPEC_SECONDARY_NAVAL_WEAPONS` |
| 완성탄 질량 | 0.832–0.834 kg | 0.834 kg | `PUBLIC_SPEC_SECONDARY_NAVAL_WEAPONS` |
| OF-84 작약 | 0.0485 kg | 0.0485 kg | `PUBLIC_SPEC_SECONDARY_NAVAL_WEAPONS` |
| 포구속도 | 자료간 880–900 m/s | 900 m/s | `PUBLIC_SPEC` 범위의 상단 채택 |
| 표적 유효거리 | 공중 4 km, 수상 5 km | 자동 교전 4,000 m | `PUBLIC_SPEC` + 보수적 공중값 채택 |
| 포각 | 고각 -12°..+88°, 선회 ±180° | 동일 | `PUBLIC_SPEC_SECONDARY_NAVAL_WEAPONS` |
| 구동속도 | 고각 50°/s, 선회 70°/s | 동일 | `PUBLIC_SPEC_SECONDARY_NAVAL_WEAPONS` |
| 장거리 burst | 20–25발 계열 공개 2차 설명 | 25발 | `PUBLIC_SPEC_SECONDARY` 적용값 |
| 근거리 burst | 400발 계열 공개 2차 설명 | 400발 | `PUBLIC_SPEC_SECONDARY` 적용값 |
| burst 휴지 | 3–5초 계열 공개 2차 설명 | 3.5초 | `PUBLIC_SPEC_SECONDARY` 범위 내 게임 채택 |

Project 956 공개 2차 자료에는 총 16,000발이라는 값도 있으나, 포좌당
ready 2,000발과 함내 예비탄/재장전의 관계가 명확하지 않다. SOV_C는
`4 × 2,000 = 8,000` 준비탄만 구현하고 전투 중 재장전은 넣지 않는다.

다음 값은 공개 장비 제원이 아니다. 모두
`SIM_TUNED_NOT_REAL_EQUIPMENT_SPEC`이며 자연 전투 결과에 맞춘 사후 보상
튜닝으로 간주해서는 안 된다.

| 항목 | 구현값 |
|---|---:|
| 최소 자동 교전거리 | 180 m |
| 근거리 burst 전환 | 2,500 m 이하 |
| 선회/고각 가속도 | 140 / 100 °/s²(공개 최대속도에 0.5초 내 도달) |
| 1축 분산 σ | 0.0018 rad |
| 항력계수 | 0.31 |
| 탄도 내부 최대 step | 0.01 s |
| 탄 최대 수명 | 5.5 s |
| 탄도해 반복 / 잔차 보정 gain | 7회 / `0.92 / max(20, v·TOF)` |
| fire-solution 각 오차 한계 | 0.24° |
| 예측 miss 한계 | 12 m |

피해량도 SIM_TUNED다. 기존 `ciwsBulletSweptHit`가 접촉을 판정한 뒤 30 mm
탄의 운동에너지와 OF-84 작약 등가를 기존 20 mm 기준 에너지로 정규화한다.
기존 WIP112 시스템 hitbox/관통/부품 피해 경로도 함께 호출하며, body와
control-surface의 구조 피해를 달리 누적한다. 누적 구조 피해가 해당 ASM
프로필의 `structuralHP`를 넘을 때만 `STRUCT_FAIL`로 퇴역시킨다. 이 환산과
부품 피해 배율은 실제 AK-630 인증 제원이 아니다.

구조 피해의 현재 게임식은 다음과 같다. 이 식 전체가 `SIM_TUNED`다.

```text
energyScale = sqrt((30 mm kineticMJ + OF-84 chemicalMJ)
                   / reference20mmKineticMJ)
damage = (controlSurface ? 3.5 : 16)
         * clamp(relativeSpeed / 1050, 0.45, 1.30)
         * (0.75 + 0.30 * ASM vulnerability)
         * energyScale
guidanceDegraded when accumulated structural damage > 0.20 * structuralHP
```

WIP112 부품 hitbox에는 관통 시 `damagePerPenHit × 1.7`, 정지탄이면
`damagePerStoppedHit × 1.4`를 적용한다. 이는 실제 탄 시험표가 아니라 기존
게임 피해 체계에 30 mm를 연결한 값이다.

### 4.2 MR-123 Vympel

공개 2차 자료에서 신뢰할 수 있는 구조 계약은 MR-123 한 기가 AK-630M
두 포좌를 통제할 수 있다는 점이다. 45 km(재밍 조건 30 km)라는 최대거리
자료는 표적 RCS, 고도와 Pd가 알려지지 않아 **운용 탐지거리로 쓰지 않는다**.

| 항목 | 구현값 | provenance |
|---|---:|---|
| 채널 / 연결 포좌 | 1표적 / 2포좌 | `PUBLIC_SPEC_SECONDARY_A213_VYMPEL` |
| 공개 최대거리 기록 | 45 km / 재밍 30 km | `PUBLIC_SPEC_SECONDARY_CONDITIONS_UNKNOWN`; 참고만 함 |
| 소형 ASM RF 기준거리 | 12,500 m | `SIM_TUNED_NOT_REAL_EQUIPMENT_SPEC` |
| 상위 cue 최대 나이 | 2.0 s | `SIM_TUNED` |
| RF 표본 주기 | 0.05 s | `SIM_TUNED` |
| local file 확인 dwell | 0.75 s | `SIM_TUNED` |
| 사격용 fresh / coast | 0.30 / 0.60 s | `SIM_TUNED` |
| 거리 오차 σ | 10 m | `SIM_TUNED` |
| 방위/고각 오차 σ | 0.10° / 0.10° | `SIM_TUNED` |
| 빔 반각 | 1.4° | `SIM_TUNED` |
| 현별 cue sector 반각 | 135° | `SIM_TUNED` |
| settle | 0.25 s | `SIM_TUNED` |
| yaw/pitch 속도 | 60 / 40 °/s | `SIM_TUNED` |
| yaw/pitch 가속도 | 120 / 80 °/s² | `SIM_TUNED` |
| SNR 최소 / Pd half 기준 | 0.28 / 1.0 | `SIM_TUNED` |
| 대역 / 대표 주파수 | H/I / 9,500 MHz | `SIM_TUNED_FAMILY_ANALOG_EXACT_CARRIER_UNKNOWN` |
| ESM 호환 power | 360 legacy game unit | `SIM_TUNED`; W, ERP가 아님 |

MR-123은 독립 광역 탐색을 하지 않는다. 기존 MR-710 관측 트랙이 cue를
제공하면 해당 방위로 지시기를 돌리고, 좁은 빔 안의 반사체에 RF 측정을
시도한다. RF SNR은 RCS, 거리의 4제곱, 장비 건강도와 저고도 해면 clutter를
반영한다. 유효 측정은 익명 위치 측정으로 α=0.64, β=0.22 local filter에
들어가며 0.75초 확인 뒤에만 포좌가 쓸 수 있다.

RF 프런트엔드의 현재 SIM_TUNED 식은 0.08 m²를 기준 반사체로 삼고,
`sea = 1 + 2.1·exp(-|elevation|/1.5°)`,
`Pd = clamp(1-exp(-SNR/1), 0.01, 0.995)`를 사용한다. CMS cue와 RF 측정의
위치 innovation gate는 `clamp(4·cueSigma + 0.012·range, 120, 1200)m`다.
이 값들은 공개 MR-123 성능값이 아니다.

MR-123의 광학 예비 통제, 정확한 실장 반응시간, 실제 파형·PRF·ECCM은 공개
근거가 부족하여 구현하지 않았다.

## 5. cue, 측정과 발사 계약

MR-710 cue 후보는 다음 조건을 모두 만족해야 한다.

- confirmed이고 센서 관측이 유지되며 관측 나이 ≤ 2초
- 식별이 `FRIEND`나 `NEUTRAL`이 아님
- 관측 classification/domain evidence 또는 관측 속도·고도에 미사일 근거가 있음
- 지시기 원점 기준 거리 ≤ 15.625 km, closure ≥ 25 m/s, CPA ≤ 700 m
- 해당 현 중심에서 ±135° 안이고 지시기 baked mask가 clear

MR-710 cue만으로는 발사하지 않는다. 지시기가 cue로 선회·settle한 뒤 자체
RF 표본을 누적해 confirmed local file을 만들고, 그 측정이 0.3초 이내일 때만
포좌에 사격 권위가 생긴다. 포좌는 같은 local file에서 미래 위치를 예측하고,
실제 탄과 같은 중력·항력 적분기로 반복 탄도해를 구한다.

최종 발사 조건은 다음 교집합이다.

```text
mount power / damage / ammunition
AND exact MR-123 equipment EMCON / damage decision
AND confirmed, fresh MR-123 local file
AND AK-630 mechanical envelope
AND AK-630 baked line-of-fire mask
AND MR-123 baked line-of-sight mask
AND 180 m <= range <= 4,000 m
AND settled servo and predicted miss gate
```

## 6. 1° 차폐 권위

`runtime-mask.json`은 원본 SOV 모델의 48,925개 삼각형/81개 mesh batch에서
오프라인 생성한다. 좌표는 `+X 함수, +Y 우현, +Z 위`다.

- grid: 방위 0..359° × 고각 -20..+90°, 각 1°
- source: 포좌 4 + 지시기 2, source당 39,960셀/4,995바이트
- 자기 assembly는 제외, 다른 가동부는 parked 원본 자세로 보수적으로 포함
- raw blocked 셀에 Chebyshev 3×3(방위/고각 각 1셀) 팽창
- 런타임 질의는 둘러싼 4셀이 모두 clear일 때만 clear
- 누락·손상·범위 밖 lookup은 fail-closed
- 기계적 포각은 이 마스크와 별도로 교집합
- 런타임 renderer read 금지

| source | raw blocked | 팽창 후 blocked | clear |
|---|---:|---:|---:|
| `ak630pf` | 12,659 | 13,465 | 26,495 |
| `ak630sf` | 12,556 | 13,313 | 26,647 |
| `ak630pa` | 6,822 | 7,486 | 32,474 |
| `ak630sa` | 6,810 | 7,519 | 32,441 |
| `basstilt1` | 12,088 | 13,975 | 25,985 |
| `basstilt2` | 11,766 | 13,796 | 26,164 |

좌우 형상을 강제로 대칭화하지 않는다. 1° 감사의 좌우 mismatch는 전방
AK-630 321셀(0.8033%), 후방 144셀(0.3604%), MR-123 1,946셀(4.8699%)이다.

## 7. EMCON, 손상과 수명주기

- MR-123 두 기는 `FIRE_CONTROL` 장비로 EMCON_B 등록된다.
- 포좌는 emitter가 아니며 별도 레이더 토글을 갖지 않는다.
- exact equipment override, master radiation silent 또는 지시기 손상은 그
  provider의 측정과 연결된 현의 두 포좌를 막는다.
- MR-710이 silent이면 cue가 없으므로 MR-123이 방사 가능 상태여도 사격하지
  않는다.
- 포좌 손상, CDC/발전 상실, 침수 또는 탄약 고갈은 해당 포좌를 막는다.
- profile의 공격 capability는 계속 false이며 VLS/Harpoon/주포/AK-630 수동
  공격 명령은 `NO_WEAPONS_INSTALLED` 또는 `SOV_NAV_EMCON_ONLY`로 닫힌다.
- 기존 저장 스키마로 포좌별 ammo/reload timer, 장비 손상과 MR-123 EMCON
  override를 보존한다. director assignment, local file, 포탑 자세·추적,
  탄체와 event ring은 저장하지 않는 전투 transient다.
- 전체 불러오기와 session/engagement reset은 포좌·지시기 transient를 새로
  만든다. engagement reset은 ammo를 보존하되 사격/서보/카운터/solution을
  초기화한다. 잘못된 inventory import는 authoritative mutation 없이 거부한다.

## 8. 3D 표시

렌더러는 fixed-step snapshot의 포좌/지시기 yaw·pitch, `firing`,
`muzzleEventSerial`, Fregat 회전만 읽는다. 기존 `*_yaw`, `*_pitch` 13개
가동 joint를 원본 source axis로 돌린다. `physicsFeedback=false`이며 반복
render 전후 operational mutation fingerprint가 같아야 한다.

SwiftShader WebGL 게이트는 노드 계층, quaternion, GL 상태와 read-only
계약을 검증한다. 실제 모바일 GPU 성능 시험은 아니다.

## 9. 공개 출처와 provenance 한계

- Rosoboronexport, “AK-630M shipborne automatic gun mount”:
  `https://roe.ru/en/production/navy/shipborne-weapons/artillery-armament/ak-630m/`
  — 4–5 km, 2,000발, 4,000–5,000 rpm, 연속 belt feed와 탄종 계열.
- NavWeaps, “Russia / USSR 30 mm AK-630”:
  `https://www.navweaps.com/Weapons/WNRussian_30mm-54_ak-630.php`
  — 탄체·완성탄·작약 질량, 900 m/s, -12°..+88°, 50/70°/s와 거리.
- Sinopa A-213/AK-630 공개 2차 정리:
  `http://www.sinopa.ee/pvo/pvo007/pvo07.htm`
  — 한 MR-123/두 포좌 구조와 burst 운용 설명.
- RussianShips, Project 956:
  `http://russianships.info/eng/warships/project_956.htm`
  — AK-630M 4기, MR-123 2기, 총 탄약 16,000발이라는 공개 2차 자료.
- `Sovremenny_Reference_Viewer_v9_1.html` 및 SOV_A registration
  — 피벗, 가동 노드와 exact source triangle. 이는 `MODEL_REGISTRATION`이지
  실제 장비 성능 출처가 아니다.

자료끼리 충돌하거나 표적 조건이 없는 값은 원문을 보존하되 게임 성능으로
직접 쓰지 않는다. 특히 MR-123의 12.5 km, RF 오차/빔/반응/servo, AK-630의
분산·항력·가속도·최소거리와 피해식은 모두 비공개 `SIM_TUNED`다.

## 10. 현재 검증 경계

최종 고정 후보에서 정적 22/22, 장비/EMCON/손상 계약 25/25, lifecycle
32/32, 자연전투 60/60, WebGL 8/8과 제한 DDG/CG legacy 비교가 모두
통과했다. 12 km 자연 하푼은 좌현 장면에서 52.133초, 우현 장면에서
53.850초에 각각 세 번째 30 mm 접촉으로 `STRUCT_FAIL`되어 함정 impact가
없었다. MR-123 또는 MR-710을 silent로 둔 대조군은 발사하지 못하고
56.367초에 함정에 명중했다. 상세 값과 최종 artifact hash는 `REPORT.md`를
따른다. MAX_THREAT 광역 회귀와 실제 휴대폰 GPU 성능은 이 제한 게이트에서
실행하지 않았다.
