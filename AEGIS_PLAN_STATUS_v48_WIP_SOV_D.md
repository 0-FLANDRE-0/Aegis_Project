# AEGIS v48 WIP SOV_D 상태

## 결과

- 기준: `Aegis_SIM_v48_WIP_SOV_C.html` — 22,258,087 bytes,
  SHA-256 `46790e9d4677eb8980f1a86ff7525d0807ff072a1ab2537ac710395c3789bd33`
- 후보: `Aegis_SIM_v48_WIP_SOV_D.html` — `22,509,852` bytes,
  SHA-256 `543370ce5dd1999e9cb0c454232be4a7033479278d65e3b574a4a442a94101df`
- packed main JS SHA-256: `539df8c8b2d09b7334b34f9756015439d047f5a3e9a3afd36e4cd4b7a98d0058`
- 작업 브랜치: `sovremenny-m22-d`
- 제출: PR #83 (`sovremenny-m22-d -> main`)
- main 병합/release/tag: 없음

## 구현 범위

- 초기형 Project 956 M-22 Uragan / `9M38_URAGAN_EARLY_SIM`
- 함수·함미 단장 발사기 2기 × 24발, 독립 약 12초 재장전 상태기계
- 3R90 Orekh / OP-3 여섯 기의 독립 exact-device 사격통제·조명 자원
- 관측 트랙 기반 의사관성 + 무선수정 중기유도, 물리 SARH/EKF + PN-only 종말유도
- 전용 685 kg/70 kg/약 15초 모터·6DOF·결정론적 RF-TDD·파편/피해 프로필
- 1도 오프라인 차폐 마스크, fail-closed 기계각/EMCON/손상/전원 판정
- owner-local 관측 기반 좁은 AUTO, 저장 가능한 재고/재장전과 transient 교전 상태
- 사용자 제공 9M38 GLB의 5.55 m read-only presentation 자산
- 9M38 전용 저고도 예측 해면 여유 명령; PN·추진·공력·핀·ESSM 경로 불변

## 핵심 검증

- 자연 Kh-35U 양성 대조군 20/20, 고정 시드 2회 동일
  - MR-710 자연 탐지 → AUTO → 레일 발사 → 무선수정 + 3R90 SARH
  - 16.897 m `MISS`, 11.696 m `KILL`; 최종적으로 ASM 격퇴
- 실제 `updateMissile` 60 Hz 저고도 행렬 12조건, 2회 비트 동일
  - 12/25/30 km × 200 m/5 km × 정지/250 m/s 접근
  - 해면 충돌 0, 200 m 여섯 조건 모두 guard 실제 소비
  - 기존 ESSM 해면 보호/공통 PN/config 함수와 ESSM 호출 block byte-exact
- 최종 고정 SHA의 정적 22/22, 런타임 26/26, 자산 8/8, 저장 18/18,
  신관 13/13, 유도 격리 17/17, 저고도 14/14, WebGL 8/8, 동적 joint
  13/13이 통과했다.
- 상속 회귀는 DDG/CG 42/42, AK-630 25/25, 자연 Harpoon 60/60을
  통과했다. 구형 단계의 revision/무장 없음 literal 3건은 기대값을
  갱신하지 않은 version-bound 부채로 분리했다.
- 권위 증거는 `docs/sovremenny/D/evidence/final-suite/`에 둔다.

## 출처 경계

- 685 kg, 70 kg, 초기 9M38 성능 범위는 직접 공개 기술값이다.
- 5.55 m/스팬, 일부 유도·연소 세부는 후기 9M38M1/공개 2차 자료의
  명시적 analog다.
- 추력 분할, 공력, 서보, RF/EKF, 신관과 resource policy 숫자는
  `SIM_TUNED`이며 실제 장비 비밀 제원으로 주장하지 않는다.
- 표시 장비명은 `3R90 Orekh / OP-3`; `MR90_*`는 레거시 내부 ID다.

## 남은 항목

- 25 km/200 m 정지: 440.9 m `LOW_SPEED`; 30 km/200 m 정지:
  4.77 km `LOW_SPEED`. 조기 해면 충돌 수정과 별개의 에너지/유도 진단이다.
- 200 m 자연 Kh-35U는 3R90 저각 차폐로 발사 보류한다.
- Kh-32 stress는 전체 체인 뒤 표적 선퇴장과 9M38 `LOW_SPEED`로 종료한다.
- 정밀 재장전 애니메이션, Moskit, AK-130, RBU/어뢰, Ka-27, SOV 자함
  선택은 후속 범위다.

상세 구현·출처·미해결 사항은 `docs/sovremenny/D/REPORT.md`, 원시 결과는
`docs/sovremenny/D/evidence/final-suite/`를 따른다.
