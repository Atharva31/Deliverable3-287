"""
Test result collection and statistics reporting.
Generates a summary matching the format used in Deliverable 2B Section 3.3.
"""

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

REPORTS_DIR = Path(__file__).parent.parent / "reports"


@dataclass
class TestResult:
    app: str
    test_id: str
    description: str
    images: list[str]
    expected_output: str
    expected_label: str
    actual_output: str
    actual_label: str
    passed: bool
    category: str
    execution_time_s: float = 0.0
    error_message: str = ""


@dataclass
class AppSummary:
    app: str
    tester: str
    plant_disease: str
    results: list[TestResult] = field(default_factory=list)

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def passed(self) -> int:
        return sum(1 for r in self.results if r.passed)

    @property
    def failed(self) -> int:
        return self.total - self.passed

    @property
    def pass_rate(self) -> float:
        return (self.passed / self.total * 100) if self.total else 0.0

    def failure_breakdown(self) -> dict[str, int]:
        categories = {}
        for r in self.results:
            if not r.passed:
                categories[r.category] = categories.get(r.category, 0) + 1
        return categories


class ReportCollector:
    """Singleton-style collector that accumulates results across test files."""

    _summaries: dict[str, AppSummary] = {}

    @classmethod
    def register_app(cls, app: str, tester: str, plant_disease: str) -> None:
        if app not in cls._summaries:
            cls._summaries[app] = AppSummary(app=app, tester=tester, plant_disease=plant_disease)

    @classmethod
    def add_result(cls, result: TestResult) -> None:
        if result.app not in cls._summaries:
            cls._summaries[result.app] = AppSummary(app=result.app, tester="", plant_disease="")
        cls._summaries[result.app].results.append(result)

    @classmethod
    def get_summary(cls, app: str) -> AppSummary | None:
        return cls._summaries.get(app)

    @classmethod
    def all_summaries(cls) -> list[AppSummary]:
        return list(cls._summaries.values())

    @classmethod
    def print_statistics(cls) -> None:
        """Print a statistics table matching Deliverable 2B Section 3.3 format."""
        print("\n" + "=" * 75)
        print("  TEST CASE ANALYSIS – AUTOMATION RUN STATISTICS")
        print("=" * 75)
        header = f"{'Application':<12} {'Tester':<26} {'Plant/Disease':<22} {'Pass':>4} {'Fail':>4} {'Total':>5} {'Rate':>7}"
        print(header)
        print("-" * 75)

        overall_pass = overall_fail = overall_total = 0
        for summary in cls.all_summaries():
            print(
                f"{summary.app:<12} {summary.tester:<26} {summary.plant_disease:<22} "
                f"{summary.passed:>4} {summary.failed:>4} {summary.total:>5} {summary.pass_rate:>6.1f}%"
            )
            overall_pass  += summary.passed
            overall_fail  += summary.failed
            overall_total += summary.total

        overall_rate = (overall_pass / overall_total * 100) if overall_total else 0
        print("-" * 75)
        print(
            f"{'Overall':<12} {'QA Wizards':<26} {'All Apps':<22} "
            f"{overall_pass:>4} {overall_fail:>4} {overall_total:>5} {overall_rate:>6.1f}%"
        )
        print("=" * 75)

        print("\n  FAILURE BREAKDOWN BY CATEGORY")
        print("-" * 50)
        categories: dict[str, dict[str, int]] = {}
        for summary in cls.all_summaries():
            breakdown = summary.failure_breakdown()
            for cat, count in breakdown.items():
                if cat not in categories:
                    categories[cat] = {}
                categories[cat][summary.app] = count

        all_apps = [s.app for s in cls.all_summaries()]
        col_w = 14
        print(f"{'Category':<35}" + "".join(f"{a:>{col_w}}" for a in all_apps))
        print("-" * (35 + col_w * len(all_apps)))
        for cat, app_counts in sorted(categories.items()):
            row = f"{cat:<35}"
            for app in all_apps:
                row += f"{app_counts.get(app, 0):>{col_w}}"
            print(row)
        print("=" * 75 + "\n")

    @classmethod
    def save_json_report(cls) -> Path:
        """Persist the full run results to reports/automation_results.json."""
        REPORTS_DIR.mkdir(exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path = REPORTS_DIR / f"automation_results_{timestamp}.json"

        data = []
        for summary in cls.all_summaries():
            data.append({
                "app": summary.app,
                "tester": summary.tester,
                "plant_disease": summary.plant_disease,
                "passed": summary.passed,
                "failed": summary.failed,
                "total": summary.total,
                "pass_rate_pct": round(summary.pass_rate, 1),
                "test_cases": [
                    {
                        "id": r.test_id,
                        "description": r.description,
                        "images": r.images,
                        "expected_label": r.expected_label,
                        "actual_label": r.actual_label,
                        "passed": r.passed,
                        "category": r.category,
                        "execution_time_s": round(r.execution_time_s, 2),
                        "error": r.error_message,
                    }
                    for r in summary.results
                ],
            })

        out_path.write_text(json.dumps(data, indent=2))
        logger.info("JSON report saved: %s", out_path)
        return out_path
