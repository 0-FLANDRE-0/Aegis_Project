# ENEMY_CAMERA_A

`Aegis_SIM_v48_WIP_TRACK_DOMAIN_MEM_A.html` 위에 적용되는 표시 전용 3D
카메라 단계다.

- 좌측 상단 `CONTROLS → CAMERA` 안에 `적함 보기`를 추가한다.
- 버튼은 시험용 `표적함 보기` 헐크가 아니라 실제 배치된
  `role === 'ENEMY'` 물리 함정 presenter를 따라간다.
- 적함 시점에서는 버튼이 `내 함선 보기`로 바뀌며 다시 누르면 자함으로
  돌아온다.
- 기존 상단 `아군함 보기 / 자함 보기` 위치와 동작은 보존한다.
- 헬기·미사일·시험 표적·부품 검사 시점과 화면 팬은 물리 함정 시점으로
  전환할 때 표시 계층에서만 해제한다.
- 적함이 없으면 알림만 표시하고 카메라와 시뮬레이션 상태는 바뀌지 않는다.

`patches.json`이 실행 변경의 전부이며 `build.py`는 기준 HTML/main SHA를
고정한다. 역변환과 packed outer HTML envelope가 byte-exact인지 빌드 때마다
검사한다.

상태: **IMPLEMENTED / TESTED**, 사용자 승인 전이며 release 또는 main 병합은
아니다.
