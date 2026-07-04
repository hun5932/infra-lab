# infra-lab

> **이 저장소에 대하여** — 금융권 클라우드 운영 도메인(SLA 관리 · 미들웨어 · Kubernetes · 모니터링)을 로컬 환경에서 직접 재현하며 학습한 핸즈온 랩 시리즈입니다. 프로덕션 운영 경험이 아닌 학습 기록이며, 공개 표준과 합성 데이터만 사용합니다.

## 구성

| 랩 | 주제 | 하이라이트 |
|---|---|---|
| [web-was](web-was/) | NGINX · Tomcat · Apache 3계층 — 설치·구성·TLS·장애 5종·버전 패치 (Docker Compose) | 단일 인스턴스 패치 순단 1.2초 실측, 세션 깨짐 vs ip_hash 실증 |
| [k8s-oss](k8s-oss/) | Kubernetes 위 오픈소스 스택 — Deployment·StatefulSet·probe·PVC (kind) | rolling update 순단 0 — web-was 패치와 실측 대비로 "무중단 = 아키텍처" 확인 |
| [observability](observability/) | SLA 가동률 계산기(Python) + Prometheus · Grafana · 알람 | up==0 알람 pending-firing 라이프사이클 실증, pytest 16 |

## 시리즈를 관통하는 질문

같은 "nginx 업데이트"인데 왜 결과가 다른가 —

```text
web-was 랩:  단일 nginx 이미지 패치        → 50회 프로브 중 4회 실패 (순단 약 1.2초)
k8s-oss 랩:  rolling update (maxUnavailable: 0) → 60회 프로브 전부 성공 (순단 0)
```

무중단은 미들웨어의 기능이 아니라 아키텍처(이중화 + 상태 기반 전환)의 산물이다 — 이 결론을 실측으로 확인하는 것이 시리즈의 축입니다.

## 빠른 시작

```bash
# web/WAS 3계층 (Docker Compose)
cd web-was && cp .env.example .env && docker compose up -d

# Kubernetes 랩 (kind)
cd k8s-oss && kind create cluster --config kind-cluster.yaml && kubectl apply -f manifests/

# SLA 계산기 (Python — 의존성 없음)
cd observability && python sla-toolkit/uptime_calc.py allow 99.9   # → 월 43.2분
```

각 랩의 세부 실행법·아키텍처·장애 시나리오는 폴더별 README 참조.

## 학습 주제

- SLA 가동률 · 허용 다운타임 · 이상치 탐지 로직의 코드화 (99.9% = 월 43.2분)
- web/WAS 미들웨어의 구성 · 장애 양상(502 vs 504) · 패치, 그리고 무중단의 조건
- Kubernetes 오브젝트(Deployment vs StatefulSet · liveness vs readiness · PVC)와 선언형 운영
- Prometheus 기반 다운타임 감지와 알람 설계 (for 유예 · 장기 윈도우 SLO의 함정)

심화 학습(Redis 세션 외부화, HPA 등)은 계속 진행 중입니다.
