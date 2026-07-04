"""가동률 이상치 탐지 — 전월 대비 편차 검사.

월간 가동률이 전월 대비 임계값(기본 ±0.05%p, **임의 예시값**)을 넘게 변하면
이상치로 표시한다. 원인 확인이 필요한 서비스를 빠르게 추리는 용도.
"""

from __future__ import annotations

import argparse

# 기본 임계값(퍼센트포인트) — 실습용 임의 예시값. 환경에 맞게 조정한다.
DEFAULT_THRESHOLD_PP = 0.05


def detect_anomalies(
    prev: dict[str, float],
    curr: dict[str, float],
    threshold_pp: float = DEFAULT_THRESHOLD_PP,
) -> list[dict]:
    """전월(prev) vs 당월(curr) 가동률 비교 → 편차 초과 서비스 목록 반환.

    반환 항목: service / prev / curr / delta_pp / direction
    """
    findings: list[dict] = []
    for svc in sorted(set(prev) | set(curr)):
        if svc not in prev or svc not in curr:
            # 서비스 신설/폐지 — 비교 불가 자체가 확인 대상
            findings.append({
                "service": svc,
                "prev": prev.get(svc),
                "curr": curr.get(svc),
                "delta_pp": None,
                "direction": "신규" if svc not in prev else "제외",
            })
            continue

        delta = round(curr[svc] - prev[svc], 4)
        if abs(delta) > threshold_pp:
            findings.append({
                "service": svc,
                "prev": prev[svc],
                "curr": curr[svc],
                "delta_pp": delta,
                "direction": "하락" if delta < 0 else "상승",
            })
    return findings


def format_report(findings: list[dict], threshold_pp: float) -> str:
    """탐지 결과를 사람이 읽는 리포트 문자열로 변환"""
    if not findings:
        return f"이상치 없음 (임계 ±{threshold_pp}%p)"

    lines = [f"이상치 {len(findings)}건 (임계 ±{threshold_pp}%p)"]
    for f in findings:
        if f["delta_pp"] is None:
            lines.append(f"  [{f['direction']}] {f['service']}: 전월 {f['prev']} → 당월 {f['curr']}")
        else:
            lines.append(
                f"  [{f['direction']}] {f['service']}: "
                f"{f['prev']}% → {f['curr']}% (Δ {f['delta_pp']:+.4f}%p)"
            )
    return "\n".join(lines)


def _demo() -> None:
    """데모 실행 — 합성 수치로 탐지 흐름 시연"""
    prev = {"web-frontend": 99.95, "api-gateway": 99.99, "batch-worker": 99.90}
    curr = {"web-frontend": 99.97, "api-gateway": 99.85, "batch-worker": 99.91, "search-index": 99.99}

    findings = detect_anomalies(prev, curr)
    print(format_report(findings, DEFAULT_THRESHOLD_PP))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="가동률 이상치 탐지 (데모)")
    p.add_argument("--demo", action="store_true", help="합성 수치 데모 실행")
    args = p.parse_args()
    _demo()
