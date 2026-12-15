# AEGIS v48 WIP SOV_C 상태

## 결과

- 기준: `Aegis_SIM_v48_WIP_SOV_B.html` — 22,233,567 bytes, SHA-256 `8b66c1da1b297e996d3cde9d4463e9a3f9862163897aa6d741e8c0477a93540e`
- 후보: `Aegis_SIM_v48_WIP_SOV_C.html` — 22,258,087 bytes, SHA-256 `46790e9d4677eb8980f1a86ff7525d0807ff072a1ab2537ac710395c3789bd33`
- 작업 브랜치: `sovremenny-ciws-c`
- release/tag: 없음

## 구현 범위

- 초기형 Project 956의 MR-123 Vympel/Bass Tilt 2기와 AK-630M 4기
- MR-710 익명 관측 cue → 현별 MR-123 자체 RF 측정/local file → 같은 현 2포좌
- AK-630 자체 레이더·emitter 0, 공격 무장·VLS·주포·attack AI fail-closed
- fixed-step 30 mm 탄도, swept 충돌, 기존 ASM subsystem/구조 피해 연결
- 1° 오프라인 차폐 마스크, 기계 포각, 정확한 EMCON·손상·저장/복원/리셋
- 13개 가동 joint의 read-only 3D 동기화

## 검증

- static/build 22/22, CIWS 계약 25/25, lifecycle 32/32
- 자연 CG 하푼 60/60: 좌현·반복·우현 구조파괴/자함 피격 0, MR-123·MR-710 침묵 대조군 발사 0/하푼 명중
- 실제 software WebGL 8/8, GL/page/core 오류 0
- 기존 DDG/CG idle·raid·damaged paired 회귀 PASS
- 전체 제한 묶음 405.344 s, 기대값·허용오차 변경 0

## 미포함

- M-22/9M38, Moskit, AK-130, RBU/어뢰, EW, Ka-27
- AK-630 함내 예비탄 재장전/애니메이션
- SOV 자함 선택, 공격 AI, 광역 회귀와 실제 모바일 GPU 계측

상세 수치·출처·원시 증거는 `docs/sovremenny/C/REPORT.md`와
`docs/sovremenny/C/evidence/final-suite/`를 따른다.
