# SOV_B 구현 전 식별·범위 차이

1. **안테나 명칭**: 뷰어의 `fregat_yaw`는 앞뒤로 배치된 굽은 두 반사판이
   함께 회전한다. 초기 Project 956의 `MR-710 Fregat-MA / Top Steer`로
   등록했다. 두꺼운 평판형 후기 `MR-760 / Top Plate`로 바꾸지 않았다.
2. **230 km 값**: 공개 2차 자료의 230 km는 전투기급 표적 탐지 수치다.
   게임의 계기 상한을 같은 230 km로 둔 것은
   `SIM_TUNED_CAPPED_TO_SECONDARY_PUBLISHED_FIGHTER_RANGE`이며 실제 장비의
   인증된 계기거리라고 주장하지 않는다.
3. **비공개 RF 값**: 정확한 주파수, 빔폭, 회전수, 오차, 수신감도와
   클러터 계수는 공개 확정값으로 취급하지 않고 모두 `SIM_TUNED`다.
4. **M-22 인계서와의 경계**: 첨부 인계서는 9M38/발사기/조사기 구현 설계다.
   SOV_B에는 공용 탐색레이더까지만 넣는다. M-22 수치나 Standard Missile
   계수를 탐색레이더에 끌어오지 않는다.
5. **기존 함정 우선**: DDG/CG의 RF, EKF, EMCON, OODA, 무장, 피해 계약은
   변경하지 않는다. SOV observer에만 독립 `FREGAT` 상태와 RNG가 생긴다.
