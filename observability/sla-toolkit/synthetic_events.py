"""합성 장애 이벤트 로그 생성기.

SLA 리포트 실습용 **가짜 데이터**를 만든다.
실제 운영 데이터는 일절 사용하지 않는다 — 서비스명·건수·시간 전부 난수 생성.
"""

from __future__ import annotations

import argparse
import csv
import random
from dataclasses import dataclass, asdict

# 합성 서비스명 풀 — 실존 서비스와 무관한 일반 명칭
SERVICE_POOL = [
    "web-frontend", "api-gateway", "auth-service", "batch-worker",
    "file-storage", "message-queue", "search-index", "report-engine",
]


@dataclass
class DowntimeEvent:
    """장애(다운타임) 이벤트 1건"""

    service: str          # 서비스명 (합성)
    day: int              # 발생일 (1~30)
    start_minute: int     # 발생 시각 (0~1439, 하루 내 분)
    duration_min: float   # 지속 시간 (분)
    cause: str            # 합성 원인 태그


CAUSE_POOL = ["deploy-rollback", "resource-spike", "network-blip", "storage-latency", "unknown"]


def generate_month(
    services: int = 5,
    max_events_per_service: int = 3,
    seed: int = 42,
) -> list[DowntimeEvent]:
    """한 달(30일)치 합성 장애 이벤트 생성.

    seed 고정으로 재현 가능(reproducible) — 실습 로그와 결과를 대조할 수 있게 한다.
    """
    rng = random.Random(seed)
    picked = rng.sample(SERVICE_POOL, k=min(services, len(SERVICE_POOL)))

    events: list[DowntimeEvent] = []
    for svc in picked:
        # 서비스마다 0~N건의 장애를 난수로 발생시킨다
        for _ in range(rng.randint(0, max_events_per_service)):
            events.append(DowntimeEvent(
                service=svc,
                day=rng.randint(1, 30),
                start_minute=rng.randint(0, 1439),
                duration_min=round(rng.uniform(0.5, 25.0), 1),
                cause=rng.choice(CAUSE_POOL),
            ))
    # 발생일 순 정렬 — 리포트 가독성
    events.sort(key=lambda e: (e.day, e.start_minute))
    return events


def total_downtime_by_service(events: list[DowntimeEvent]) -> dict[str, float]:
    """서비스별 월간 다운타임 합계(분) 집계"""
    acc: dict[str, float] = {}
    for e in events:
        acc[e.service] = round(acc.get(e.service, 0.0) + e.duration_min, 1)
    return acc


def write_csv(events: list[DowntimeEvent], path: str) -> None:
    """이벤트 목록을 CSV로 저장 — 리포트 파이프라인 입력용"""
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["service", "day", "start_minute", "duration_min", "cause"])
        w.writeheader()
        for e in events:
            w.writerow(asdict(e))


def main() -> None:
    """CLI 진입점"""
    p = argparse.ArgumentParser(description="합성 장애 이벤트 생성기 (실습용 가짜 데이터)")
    p.add_argument("--services", type=int, default=5)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", default="synthetic_events.csv")
    args = p.parse_args()

    events = generate_month(services=args.services, seed=args.seed)
    write_csv(events, args.out)

    print(f"합성 이벤트 {len(events)}건 생성 → {args.out}")
    for svc, mins in sorted(total_downtime_by_service(events).items()):
        print(f"  {svc:15s} 월간 다운타임 {mins:6.1f}분")


if __name__ == "__main__":
    main()
