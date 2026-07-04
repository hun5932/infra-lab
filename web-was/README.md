# infra-lab-web-was

> **이 저장소에 대하여** — 금융권 클라우드 운영 도메인의 web/WAS 미들웨어 구성을 **로컬에서 직접 재현하며 학습한 핸즈온 기록**입니다. 프로덕션 운영 경험이 아닌 학습 기록이며, 공개 표준과 합성 데이터만 사용합니다.

## 1. 학습 목표

web/WAS 미들웨어의 **설치 → 구성 → 프록시 연결 → TLS → 무중단 재기동 → 버전 업그레이드(패치)** 전 과정을 손으로 익힌다:

- **NGINX** — 리버스 프록시, upstream 로드밸런싱(2대), 헬스 기반 페일오버, 자체서명 TLS
- **Tomcat ×2** — 샘플 앱 배포, 세션 동작(라운드로빈 vs ip_hash 비교), healthcheck
- **Apache httpd** — 가상호스트, 정적/동적 분리
- **MySQL · Redis** — 초기화, 헬스체크, 백업(mysqldump)·장애 실습

## 2. 아키텍처

```mermaid
graph LR
    C[클라이언트] -->|:8080 http / :8443 https| N[NGINX<br>리버스 프록시 + LB]
    N -->|round-robin| T1[Tomcat 1<br>샘플 JSP]
    N -->|round-robin| T2[Tomcat 2<br>샘플 JSP]
    C -->|:8081 정적| A[Apache httpd<br>가상호스트]
    T1 -.-> M[(MySQL 8)]
    T2 -.-> M
    T1 -.-> R[(Redis 7)]
    T2 -.-> R
```

## 3. 실행 방법

```bash
cp .env.example .env       # 비밀번호 설정 (커밋 안 됨)
docker compose up -d
docker compose ps          # 전 서비스 healthy 확인

curl -s localhost:8080     # 새로고침마다 응답 노드(tomcat1/2) 교차 확인
curl -s localhost:8081     # Apache 정적 페이지
```

## 4. 실습 로그

| Day | 내용 |
|---|---|
| day-03 | 스택 첫 기동 — 6서비스 healthy, 페일오버 실증, 라운드로빈 미관측→워커별 카운터 규명 |
| day-04 | 세션 실험 — 라운드로빈에서 세션 깨짐(카운터 항상 1) vs ip_hash 고정(1→5) 실증 |
| day-05 | 자체서명 TLS(:8443) + MySQL 백업→변경→복원 사이클 |
| day-06 | 장애 5종 — 504의 이유(timeout vs RST), nginx -t의 가치, 회복 시간 실측 |
| day-07 | NGINX 1.27→1.29 패치 — 50회 프로브로 순단 1.2초 실측, 롤백 계획 |

## 5. 장애 시나리오 (계획 — 실행하며 기록)

| # | 시나리오 | 주입 방법 | 관찰 포인트 |
|---|---|---|---|
| 1 | WAS 1대 다운 → 페일오버 | `docker stop lab-tomcat1` | 502 없이 tomcat2로 라우팅되는가, `max_fails` 동작 |
| 2 | WAS 전체 다운 → 502 | 두 대 모두 stop | NGINX 에러 로그, 클라이언트 응답 |
| 3 | Redis 장애 | `docker stop lab-redis` | 의존 기능 영향 범위 |
| 4 | NGINX 설정 오류 → 롤백 | 문법 오류 넣고 `nginx -t`·reload | 검증 실패 시 기존 프로세스 유지되는가 |
| 5 | MySQL 재시작 중 요청 | `docker restart lab-mysql` | healthcheck 회복 시간, 재시도 동작 |

## 6. 트러블슈팅 하이라이트

1. **라운드로빈이 안 보였다** — 단발 curl 6회가 전부 같은 노드. 원인: NGINX 라운드로빈 카운터는 워커별 독립이라 새 커넥션마다 다른 워커에 붙으면 첫 픽만 보임. keepalive 연속 요청으로 교차 실증
2. **WAS 전체 다운 시 502가 아닌 504** — 정지 컨테이너로의 연결이 거부(RST)가 아닌 타임아웃으로 떨어짐. `proxy_connect_timeout 3s`×2대 = rt 6.007s 후 504
3. **`nginx -t` 없이 restart 했다면** — 문법 오류 주입 실험에서 검증 실패 중에도 기존 프로세스는 200 유지. 변경 전 사전테스트의 존재 이유
