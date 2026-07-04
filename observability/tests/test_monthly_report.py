"""monthly_report 단위 테스트 — 집계·판정·이상치 연결 검증."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "sla-toolkit"))

from monthly_report import build_report, load_events_csv, render_text  # noqa: E402
from synthetic_events import generate_month, write_csv  # noqa: E402


class TestMonthlyReport:
    """월간 리포트 파이프라인 검증"""

    def test_csv_roundtrip(self, tmp_path):
        # 생성 → CSV 저장 → 로드 시 다운타임 합계가 보존돼야 한다
        events = generate_month(seed=42)
        csv_path = tmp_path / "events.csv"
        write_csv(events, str(csv_path))

        loaded = load_events_csv(str(csv_path))
        assert abs(sum(loaded.values()) - sum(e.duration_min for e in events)) < 0.5

    def test_target_violation_detected(self):
        # 43.2분 초과 다운타임 → 99.9% 목표 위반으로 판정돼야 한다
        report = build_report({"bad-svc": 50.0, "good-svc": 10.0}, target_percent=99.9)
        by_name = {s["service"]: s for s in report["services"]}
        assert by_name["bad-svc"]["meets_target"] is False
        assert by_name["good-svc"]["meets_target"] is True
        assert report["summary"] == {"total_services": 2, "met": 1, "violated": 1}

    def test_boundary_exactly_43_2(self):
        # 경계값: 정확히 43.2분이면 가동률 99.9% → 충족(>=)
        report = build_report({"edge-svc": 43.2}, target_percent=99.9)
        svc = report["services"][0]
        assert svc["uptime_percent"] == 99.9
        assert svc["meets_target"] is True

    def test_anomaly_integration(self):
        # 전월 데이터 제공 시 이상치 탐지가 리포트에 포함돼야 한다
        prev = {"svc-a": 99.99}
        report = build_report({"svc-a": 50.0}, prev_uptime=prev)  # 급락
        assert len(report["anomalies"]) == 1
        assert report["anomalies"][0]["direction"] == "하락"

    def test_render_contains_summary(self):
        text = render_text(build_report({"svc": 10.0}))
        assert "월간 SLA 리포트" in text
        assert "요약" in text
