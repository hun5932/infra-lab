# infra-lab-k8s-oss

> **이 저장소에 대하여** — 금융권 클라우드 운영 도메인의 Kubernetes·오픈소스 스택 구성을 **로컬에서 직접 재현하며 학습한 핸즈온 기록**입니다. 프로덕션 운영 경험이 아닌 학습 기록이며, 공개 표준과 합성 데이터만 사용합니다.

## 1. 학습 목표

Kubernetes 위에 오픈소스 스택(nginx·redis·mysql)을 올리며 핵심 오브젝트를 손으로 익힌다:

- **Deployment vs StatefulSet** — 무상태(nginx·redis)와 상태 있는(mysql) 워크로드의 차이
- **ConfigMap / Secret** — 설정·자격증명을 이미지와 분리
- **probe** — liveness(재시작)와 readiness(트래픽 제외)의 다른 역할
- **rolling update** — `maxUnavailable: 0`으로 무중단 배포
- **PVC** — pod가 죽어도 데이터가 남는 이유
- **장애 주입** — pod kill 후 셀프힐링 관찰

## 2. 아키텍처

```mermaid
graph TB
    subgraph HOST["호스트 (Windows + Docker Desktop)"]
        subgraph KIND["kind 클러스터 (단일 노드)"]
            subgraph NS["namespace: infra-lab"]
                SVC[Service NodePort :30080] --> P1[nginx pod 1]
                SVC --> P2[nginx pod 2]
                CM[ConfigMap<br>정적 콘텐츠] -.-> P1
                CM -.-> P2
                RS[redis pod] 
                MS[mysql-0<br>StatefulSet] --- PVC[(PVC 1Gi)]
                SEC[Secret<br>DB 자격증명] -.-> MS
            end
        end
    end
    C[브라우저 :8090] --> SVC
```

**개념 연결 — 가상화 기반 프라이빗 클라우드 위의 k8s (일반 구조)**: 프라이빗 클라우드는 통상 하이퍼바이저(예: vSphere) 위 VM들이 k8s 노드가 되는 형태다. 이 랩의 kind는 "컨테이너가 노드 역할"을 하는 축소 모형 — 오브젝트·운영 개념은 동일하다.

## 3. 실행 방법

```bash
kind create cluster --config kind-cluster.yaml   # 클러스터 생성
kubectl apply -f manifests/                      # 전체 배포
kubectl get pods -n infra-lab -w                 # Ready 대기
curl localhost:8090                              # NodePort 경유 접속
```

## 4. 실습 로그

| Day | 내용 |
|---|---|
| day-01 | 클러스터 생성 + 전체 배포 + NodePort 접속 |
| day-02 | rolling update 무중단(프로브 60/60) + pod kill 셀프힐링 + PVC 영속성 실증 |

## 5. 장애·운영 시나리오

| # | 시나리오 | 방법 | 관찰 포인트 |
|---|---|---|---|
| 1 | pod 강제 삭제 | `kubectl delete pod <nginx-pod>` | ReplicaSet이 즉시 재생성 (셀프힐링) |
| 2 | rolling update | ConfigMap v2 반영 + rollout restart | `maxUnavailable: 0` — 요청 프로브로 무중단 확인 |
| 3 | mysql pod 재시작 | `kubectl delete pod mysql-0` | 재생성 후 **PVC 데이터 유지** 확인 |
| 4 | readiness 실패 | probe 경로 고장 | Service에서 제외되지만 재시작은 안 됨 (liveness와 차이) |

## 6. 트러블슈팅 하이라이트

- **Running ≠ Ready**: pod 삭제 직후 재생성된 pod가 `0/1 Running` — 살아있지만 readiness probe 통과 전이라 Service 트래픽에서 제외 상태. 두 상태의 구분이 무중단의 핵심
- **rolling update 순단 0의 조건**: `maxUnavailable: 0` — 새 pod가 Ready 된 후에야 구 pod 제거. 단일 인스턴스 패치(순단 발생)와의 차이는 미들웨어가 아니라 아키텍처
