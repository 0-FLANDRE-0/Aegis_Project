# SOV_B — Project 956 초기형 MR-710 센서 단계

SOV_B는 `DEFENSE_OODA_A` 제품 위에서 SOV_A의 비무장 NPC 소브레멘니급에
초기형 `MR-710 Fregat-MA`(NATO `Top Steer`) 3차원 대공·대수상 탐색
레이더만 연결한다. 후기 `MR-760 Fregat-MAE / Top Plate`는 설치하지 않는다.

이 단계는 센서 선행 단계다. M-22 Uragan/9M38, 3R90/MR-90 조사기,
Moskit, AK-130, AK-630, RBU, 어뢰, Ka-27은 계속 비활성이다. 따라서
소브레멘니는 적·중립 NPC로 배치해 자연 탐지·방사·피탐·EMCON·손상만
시험할 수 있고, 자함 선택이나 공격 명령은 사용할 수 없다.

## 재현

```sh
python docs/sovremenny/B/build.py \
  Aegis_SIM_v48_WIP_DEFENSE_OODA_A.html \
  /tmp/Aegis_SIM_v48_WIP_SOV_B.html
cmp /tmp/Aegis_SIM_v48_WIP_SOV_B.html Aegis_SIM_v48_WIP_SOV_B.html

python docs/sovremenny/B/run_suite.py \
  Aegis_SIM_v48_WIP_DEFENSE_OODA_A.html \
  Aegis_SIM_v48_WIP_SOV_B.html \
  /tmp/sov-b-evidence
```

빌드는 C55의 `data-c55-index="13"` 메인 런타임을 무손실로 풀고,
명명된 계약 지점만 패치한 뒤 고정 gzip 시각으로 다시 압축한다. 최종
제품은 같은 입력에서 byte-exact로 재생성된다.

## 진단 API

- `window.__SOV_B__.snapshot()` — MR-710 회전각, dwell, EMCON/장비 결정,
  익명 트랙과 통계
- `window.__SOV_B__.profile()` — SOV_B ShipProfile
- `window.__SOV_B__.emitters()` — 물리 방사 장비 등록
- `window.__SOV_B__.sourceAudit()` — MR-710/Top Steer 및 모델 노드 감사

상세 구현·검증·제한은 [REPORT.md](REPORT.md)를 따른다.
