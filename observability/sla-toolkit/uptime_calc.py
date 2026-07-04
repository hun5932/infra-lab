"""SLA 가동률 계산기 — 공개 SLA 공식의 일반화 재구현.

가동률(%)과 허용 다운타임을 상호 변환한다.
예: 99.9% SLA → 30일 기준 월 43.2분 허용 다운타임.

참고: 모든 공식은 공개 표준(SLA 일반 정의) 기반이다.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass

# 기간별 총 분(minute) 상수 — 30일 월 기준이 SLA 계산의 관례적 기본값
PERIOD_MINUTES = {
    "day": 24 * 60,            # 1,440분
    "week": 7 * 24 * 60,       # 10,080분
    "month": 30 * 24 * 60,     # 43,200분 (30일 기준)
    "year": 365 * 24 * 60,     # 525,600분
}


@dataclass
class SlaResult:
    """SLA 계산 결과 — 가동률과 허용/실측 다운타임을 함께 보관"""

    sla_percent: float        # 가동률 목표 또는 실측치 (%)
    period: str               # 기준 기간 (day/week/month/year)
    allowed_downtime_min: float  # 해당 기간의 허용 다운타임 (분)


def sla_to_allowed_downtime(sla_percent: float, period: str = "month") -> SlaResult:
    """SLA 목표치(%) → 기간별 허용 다운타임(분) 계산.

    >>> sla_to_allowed_downtime(99.9).allowed_downtime_min
    43.2
    """
    if not 0 < sla_percent <= 100:
        raise ValueError(f"SLA 퍼센트는 0~100 범위여야 합니다: {sla_percent}")
    if period not in PERIOD_MINUTES:
        raise ValueError(f"지원 기간: {list(PERIOD_MINUTES)} — 입력값: {period}")

    total = PERIOD_MINUTES[period]
    allowed = total * (1 - sla_percent / 100)
    return SlaResult(sla_percent, period, round(allowed, 4))


def uptime_percent(total_minutes: float, downtime_minutes: float) -> float:
    """실측 다운타임(분) → 가동률(%) 계산.

    >>> uptime_percent(43200, 43.2)
    99.9
    """
    if total_minutes <= 0:
        raise ValueError("총 시간은 0보다 커야 합니다")
    if downtime_minutes < 0 or downtime_minutes > total_minutes:
        raise ValueError("다운타임은 0 이상, 총 시간 이하여야 합니다")

    return round((total_minutes - downtime_minutes) / total_minutes * 100, 4)


def meets_sla(measured_percent: float, target_percent: float) -> bool:
    """실측 가동률이 SLA 목표를 충족하는지 판정"""
    return measured_percent >= target_percent


def _build_parser() -> argparse.ArgumentParser:
    """CLI 인자 파서 구성"""
    p = argparse.ArgumentParser(description="SLA 가동률 ↔ 허용 다운타임 변환기")
    sub = p.add_subparsers(dest="cmd", required=True)

    # sla → 허용 다운타임
    a = sub.add_parser("allow", help="SLA %% → 허용 다운타임(분)")
    a.add_argument("sla", type=float, help="SLA 목표 퍼센트 (예: 99.9)")
    a.add_argument("--period", default="month", choices=PERIOD_MINUTES)

    # 실측 다운타임 → 가동률
    u = sub.add_parser("uptime", help="다운타임(분) → 가동률 %%")
    u.add_argument("downtime", type=float, help="실측 다운타임 (분)")
    u.add_argument("--period", default="month", choices=PERIOD_MINUTES)
    u.add_argument("--target", type=float, default=None, help="SLA 목표 %% (충족 판정용)")
    return p


def main() -> None:
    """CLI 진입점 — 단계별 결과를 시각적으로 출력"""
    args = _build_parser().parse_args()

    if args.cmd == "allow":
        r = sla_to_allowed_downtime(args.sla, args.period)
        print(f"SLA {r.sla_percent}% ({r.period} 기준)")
        print(f"→ 허용 다운타임: {r.allowed_downtime_min}분"
              f" (= {r.allowed_downtime_min / 60:.2f}시간)")
    elif args.cmd == "uptime":
        total = PERIOD_MINUTES[args.period]
        pct = uptime_percent(total, args.downtime)
        print(f"다운타임 {args.downtime}분 / 총 {total}분 ({args.period})")
        print(f"→ 가동률: {pct}%")
        if args.target is not None:
            ok = meets_sla(pct, args.target)
            print(f"→ SLA {args.target}% 충족: {'충족' if ok else '미충족'}")


if __name__ == "__main__":
    main()
