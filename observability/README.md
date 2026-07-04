# infra-lab-observability

> **이 저장소에 대하여** — 금융권 클라우드 운영 도메인의 SLA 가동률 관리 로직과 모니터링 스택을 **로컬에서 직접 재현하며 학습한 핸즈온 기록**입니다. 프로덕션 운영 경험이 아닌 학습 기록이며, **공개 표준과 합성 데이터만** 사용합니다.

## 1. 학습 목표

- **SLA 가동률 공식의 코드화** — 가동률(%) ↔ 허용 다운타임(분) 변환, 실측 검증, 이상치 탐지를 Python으로 재구현
- **Prometheus + Grafana 모니터링 스택** 구축 — exporter 연결, 가동률 대시보드, `up == 0` 알람(다운타임 감지 = SLA 위반 시뮬레이션)

## 2. 구성

```text
infra-lab-observability/
├── sla-toolkit/              # Python — Docker 불필요, 즉시 실행
│   ├── uptime_calc.py        #   가동률 ↔ 허용 다운타임 계산기 (CLI)
│   ├── synthetic_events.py   #   합성 장애 이벤트 생성기 (실습용 가짜 데이터)
│   ├── anomaly_check.py      #   전월 대비 이상치 탐지
│   └── monthly_report.py     #   CSV → 서비스별 가동률 월간 리포트 (집계·판정·이상치 통합)
├── tests/                    # pytest 단위 테스트 (16개)
└── monitoring/               # Prometheus + Grafana + exporter + 알람 (compose)
    ├── docker-compose.yml    #   :9090 prometheus / :3000 grafana / :8082 demo-nginx
    └── prometheus/           #   scrape 설정 + up==0 알람 룰
```

## 3. 실행 방법

```bash
# 99.9% SLA의 월간 허용 다운타임 계산
python sla-toolkit/uptime_calc.py allow 99.9
# → 허용 다운타임: 43.2분

# 실측 다운타임 60분의 가동률과 SLA 충족 판정
python sla-toolkit/uptime_calc.py uptime 60 --target 99.9

# 합성 이벤트 한 달치 생성 → CSV
python sla-toolkit/synthetic_events.py --services 5 --out synthetic_events.csv

# 이상치 탐지 데모
python sla-toolkit/anomaly_check.py --demo

# E2E: 합성 이벤트 → 월간 SLA 리포트
python sla-toolkit/monthly_report.py synthetic_events.csv --target 99.9

# 테스트
python -m pytest tests/ -v
```

## 4. 실습 로그

| Day | 내용 |
|---|---|
| day-01 | SLA 계산기 3종 + 테스트 작성, 99.9%→43.2분 공식 검증 |
| day-02 | 월간 리포트 파이프라인 (집계→산출→판정→이상치), 테스트 16개 |
| day-03 | Prometheus+Grafana 기동, up==0 알람 발화 실증 (pending→firing 라이프사이클) |

## 5. 장애 시나리오 — 실증 완료

**다운타임 주입 → 알람 발화 사이클** (`docker stop obs-nginx-exporter`):

```text
+0s   정지 (다운타임 시작)
+12s  TargetDown: pending     ← 조건(up==0) 충족, for 15s 유예 중
+32s  TargetDown: firing      ← 발화 = "다운타임 감지" (SLA 위반 시뮬레이션)
복구 후 TargetDown 해소 확인
```

- 배운 것 ①: `for` 절 = 순단 오탐 방지 유예 — 짧으면 노이즈, 길면 감지 지연 (SLA 다운타임 집계 시작점과 직결)
- 배운 것 ②: `AvailabilityBelowSlo`(30일 평균 < 99.9%)는 수집 이력이 몇 분뿐일 때 40초 다운에도 pending — **장기 윈도우 SLO 알람은 이력이 윈도우보다 짧으면 과민**하다

## 6. 트러블슈팅 하이라이트

- **장기 윈도우 SLO 알람의 과민**: 수집 이력이 몇 분뿐일 때 `avg_over_time(up[30d])`는 사실상 전체 이력 평균 — 40초 다운에도 SLO 미달 pending. 신규 시스템 온보딩 직후 알람이 시끄러운 구조적 이유
- **exporter 3단 구조**: nginx는 자체 Prometheus 메트릭이 없음 → `stub_status`(노출) → exporter(변환) → Prometheus(수집)
