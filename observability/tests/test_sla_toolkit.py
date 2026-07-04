"""sla-toolkit 단위 테스트 — pytest.

핵심 검증: 99.9% → 월 43.2분 공식, 역변환 일관성, 이상치 탐지 경계값.
"""

import sys
from pathlib import Path

import pytest

# sla-toolkit 디렉토리를 import 경로에 추가 (하이픈 폴더명이라 경로 주입 방식 사용)
sys.path.insert(0, str(Path(__file__).parent.parent / "sla-toolkit"))

from anomaly_check import DEFAULT_THRESHOLD_PP, detect_anomalies  # noqa: E402
from synthetic_events import generate_month, total_downtime_by_service  # noqa: E402
from uptime_calc import meets_sla, sla_to_allowed_downtime, uptime_percent  # noqa: E402


class TestUptimeCalc:
    """가동률 계산 공식 검증"""

    def test_999_gives_43_2_minutes_per_month(self):
        # 관례적 기준값: 99.9% = 30일 월 기준 43.2분
        assert sla_to_allowed_downtime(99.9, "month").allowed_downtime_min == 43.2

    def test_9999_gives_4_32_minutes_per_month(self):
        assert sla_to_allowed_downtime(99.99, "month").allowed_downtime_min == pytest.approx(4.32)

    def test_roundtrip_consistency(self):
        # SLA → 다운타임 → 가동률 역변환이 원래 값과 일치해야 한다
        r = sla_to_allowed_downtime(99.9, "month")
        assert uptime_percent(43200, r.allowed_downtime_min) == 99.9

    def test_invalid_sla_raises(self):
        with pytest.raises(ValueError):
            sla_to_allowed_downtime(0)
        with pytest.raises(ValueError):
            sla_to_allowed_downtime(101)

    def test_downtime_exceeding_total_raises(self):
        with pytest.raises(ValueError):
            uptime_percent(100, 200)

    def test_meets_sla_boundary(self):
        # 경계값: 정확히 목표치면 충족
        assert meets_sla(99.9, 99.9) is True
        assert meets_sla(99.8999, 99.9) is False


class TestSyntheticEvents:
    """합성 데이터 생성 검증"""

    def test_seed_reproducible(self):
        # 같은 seed → 같은 결과 (재현성)
        a = generate_month(seed=7)
        b = generate_month(seed=7)
        assert a == b

    def test_aggregation_sums_match(self):
        events = generate_month(seed=42)
        agg = total_downtime_by_service(events)
        # 집계 합 == 개별 이벤트 합 (소수점 반올림 허용)
        assert sum(agg.values()) == pytest.approx(sum(e.duration_min for e in events), abs=0.5)


class TestAnomalyCheck:
    """이상치 탐지 경계값 검증"""

    def test_within_threshold_not_flagged(self):
        prev, curr = {"svc": 99.90}, {"svc": 99.94}  # Δ +0.04 < 0.05
        assert detect_anomalies(prev, curr, DEFAULT_THRESHOLD_PP) == []

    def test_exceeding_threshold_flagged(self):
        prev, curr = {"svc": 99.90}, {"svc": 99.80}  # Δ -0.10 > 0.05
        findings = detect_anomalies(prev, curr, DEFAULT_THRESHOLD_PP)
        assert len(findings) == 1
        assert findings[0]["direction"] == "하락"

    def test_new_service_flagged(self):
        findings = detect_anomalies({}, {"new-svc": 99.99})
        assert findings[0]["direction"] == "신규"
