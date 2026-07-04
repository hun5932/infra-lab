"""월간 SLA 리포트 생성기 — 합성 이벤트 CSV → 서비스별 가동률 리포트.

파이프라인: synthetic_events.py(CSV 생성) → 본 스크립트(집계·판정·리포트)
uptime_calc(가동률 공식)와 anomaly_check(이상치 탐지)를 조합한다.

실습 포인트: 일반적인 "월간 SLA 보고 사이클"을 합성 데이터 위에서 재현
(집계 → 가동률 산출 → 목표 판정 → 전월 대비 이상치 → 사람이 읽는 리포트).
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from anomaly_check import DEFAULT_THRESHOLD_PP, detect_anomalies, format_report
from uptime_calc import PERIOD_MINUTES, meets_sla, uptime_percent


def load_events_csv(path: str) -> dict[str, float]:
    """이벤트 CSV → 서비스별 월간 다운타임 합계(분).

    synthetic_events.py의 출력 형식(service, day, start_minute, duration_min, cause)을 읽는다.
    """
    acc: dict[str, float] = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            svc = row["service"]
            acc[svc] = round(acc.get(svc, 0.0) + float(row["duration_min"]), 1)
    return acc


def build_report(
    downtime_by_service: dict[str, float],
    target_percent: float = 99.9,
    prev_uptime: dict[str, float] | None = None,
) -> dict:
    """서비스별 가동률 산출 + SLA 판정 + (선택) 전월 대비 이상치.

    반환: {"period_minutes", "target_percent", "services": [...], "summary": {...}, "anomalies": [...]}
    """
    total = PERIOD_MINUTES["month"]
    services = []
    curr_uptime: dict[str, float] = {}

    for svc in sorted(downtime_by_service):
        down = downtime_by_service[svc]
        pct = uptime_percent(total, down)
        curr_uptime[svc] = pct
        services.append({
            "service": svc,
            "downtime_min": down,
            "uptime_percent": pct,
            "meets_target": meets_sla(pct, target_percent),
        })

    met = sum(1 for s in services if s["meets_target"])
    report = {
        "period_minutes": total,
        "target_percent": target_percent,
        "services": services,
        "summary": {
            "total_services": len(services),
            "met": met,
            "violated": len(services) - met,
        },
        # 전월 데이터가 있으면 이상치 탐지까지 수행
        "anomalies": detect_anomalies(prev_uptime, curr_uptime) if prev_uptime else [],
    }
    return report


def render_text(report: dict) -> str:
    """리포트 dict → 사람이 읽는 월간 리포트 텍스트"""
    t = report["target_percent"]
    lines = [
        "=" * 52,
        f" 월간 SLA 리포트 (합성 데이터) — 목표 가동률 {t}%",
        "=" * 52,
        f"{'서비스':<16}{'다운타임(분)':>12}{'가동률(%)':>11}  판정",
        "-" * 52,
    ]
    for s in report["services"]:
        mark = "충족" if s["meets_target"] else "미달"
        lines.append(
            f"{s['service']:<16}{s['downtime_min']:>12.1f}{s['uptime_percent']:>11.4f}  {mark}"
        )
    sm = report["summary"]
    lines += [
        "-" * 52,
        f" 요약: {sm['total_services']}개 서비스 중 충족 {sm['met']} / 위반 {sm['violated']}",
    ]
    if report["anomalies"]:
        lines += ["", format_report(report["anomalies"], DEFAULT_THRESHOLD_PP)]
    return "\n".join(lines)


def main() -> None:
    """CLI 진입점 — CSV 입력, 텍스트/JSON 출력"""
    p = argparse.ArgumentParser(description="월간 SLA 리포트 생성 (합성 이벤트 CSV 입력)")
    p.add_argument("csv_path", help="synthetic_events.py가 생성한 CSV 경로")
    p.add_argument("--target", type=float, default=99.9, help="SLA 목표 %% (기본 99.9)")
    p.add_argument("--json-out", default=None, help="JSON 리포트 저장 경로 (선택)")
    args = p.parse_args()

    downtime = load_events_csv(args.csv_path)
    report = build_report(downtime, target_percent=args.target)
    print(render_text(report))

    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"\nJSON 저장: {args.json_out}")


if __name__ == "__main__":
    main()
