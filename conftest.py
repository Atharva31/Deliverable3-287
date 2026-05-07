"""
conftest.py – Pytest fixtures shared across all Appium test modules.

Provides:
  • Appium driver lifecycle (create on session-start, quit after test)
  • Test data loading from JSON
  • Test image injection into simulator/emulator before each test
  • Result capture and final statistics report
"""

import json
import logging
import time
from pathlib import Path

import pytest
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

from utils.driver_factory import create_driver, quit_driver
from utils.media_utils import inject_test_images, verify_images_exist
from utils.report_utils import ReportCollector, TestResult

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Paths
# ─────────────────────────────────────────────────────────────────────────────
TEST_DATA_DIR = Path(__file__).parent / "test_data"


# ─────────────────────────────────────────────────────────────────────────────
# Test data loading helpers
# ─────────────────────────────────────────────────────────────────────────────

def load_test_data(app_name: str) -> dict:
    """Load test data JSON for a given app."""
    path = TEST_DATA_DIR / f"{app_name}_test_data.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def get_test_cases(app_name: str) -> list[dict]:
    return load_test_data(app_name)["test_cases"]


def get_app_meta(app_name: str) -> dict:
    data = load_test_data(app_name)
    return {
        "app": data["app"],
        "platform": data["platform"],
        "tester": data["tester"],
        "plant": data["plant"],
        "disease": data["disease"],
    }


# ─────────────────────────────────────────────────────────────────────────────
# Parametrize helpers – used in test files
# ─────────────────────────────────────────────────────────────────────────────

def parametrize_app(app_name: str):
    """
    Return (ids, test_cases) for use with @pytest.mark.parametrize.
    Each test case dict is a single param; the ID is the test case ID.
    """
    cases = get_test_cases(app_name)
    ids = [tc["id"] for tc in cases]
    return ids, cases


# ─────────────────────────────────────────────────────────────────────────────
# Session-scoped: register apps with the report collector
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture(scope="session", autouse=True)
def register_apps_with_reporter():
    for app_key in ["blossom", "plantix", "agrio", "plantid"]:
        try:
            meta = get_app_meta(app_key)
            ReportCollector.register_app(
                app=meta["app"],
                tester=meta["tester"],
                plant_disease=f"{meta['plant']} / {meta['disease']}",
            )
        except FileNotFoundError:
            pass
    yield


# ─────────────────────────────────────────────────────────────────────────────
# Session-scoped: print + save summary after all tests
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture(scope="session", autouse=True)
def final_report(register_apps_with_reporter):
    yield
    ReportCollector.print_statistics()
    out = ReportCollector.save_json_report()
    logger.info("Automation results saved to: %s", out)


def pytest_sessionfinish(session, exitstatus):
    """Auto-generate the comprehensive HTML report after every pytest run."""
    try:
        import generate_report
        generate_report.main()
        print("\n\nAutomation report → reports/automation_report.html")
    except Exception as exc:
        print(f"\n[report] Could not generate automation_report.html: {exc}")


# ─────────────────────────────────────────────────────────────────────────────
# Function-scoped driver fixtures – one Appium session per test
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def blossom_driver():
    """Appium driver for Blossom (iOS)."""
    driver = create_driver("blossom")
    yield driver
    quit_driver(driver)


@pytest.fixture
def plantix_driver():
    """Appium driver for Plantix (Android). Forces MainActivity on every test."""
    import subprocess
    from pathlib import Path as _Path
    _ADB = str(_Path.home() / "Library/Android/sdk/platform-tools/adb")
    _PKG = "com.peat.GartenBank"
    _MAIN = "com.rob.plantix.base.activities.MainActivity"

    driver = create_driver("plantix")

    # Appium with noReset=True doesn't always launch the app.
    # Use adb am start to force the specific activity every time.
    subprocess.run(
        [_ADB, "shell", "am", "start", "-n", f"{_PKG}/{_MAIN}"],
        check=True, capture_output=True,
    )
    time.sleep(4)
    yield driver
    quit_driver(driver)


@pytest.fixture
def agrio_driver():
    """Appium driver for Agrio (iOS)."""
    driver = create_driver("agrio")
    yield driver
    quit_driver(driver)


@pytest.fixture
def plantid_driver():
    """Appium driver for Plant.Id (iOS)."""
    driver = create_driver("plantid")
    yield driver
    quit_driver(driver)


# ─────────────────────────────────────────────────────────────────────────────
# Image injection fixture (used per test case)
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def inject_images(request):
    """
    Fixture factory that injects test images into the device before a test.
    Usage in a test:
        inject_images(driver, "blossom", ["photo1.jpg", "photo2.jpg"], "iOS")
    """
    def _inject(driver, app_name: str, filenames: list[str], platform: str):
        inject_test_images(driver, app_name, filenames, platform)
        time.sleep(1.5)  # allow Photos app to index
    return _inject


# ─────────────────────────────────────────────────────────────────────────────
# Result recording helper (used inside test functions)
# ─────────────────────────────────────────────────────────────────────────────

def record_result(
    app_display_name: str,
    tc: dict,
    actual_output: str,
    actual_label: str,
    start_time: float,
    error: str = "",
) -> bool:
    """
    Compare actual vs expected, record in ReportCollector, return pass/fail bool.

    Matching logic:
      - expected "disease"   → actual must contain "disease"
      - expected "healthy"   → actual must be "healthy"
      - expected "uncertain" → any of "uncertain", "no_result", "blurry_error",
                               "detection_failed" is acceptable
    """
    expected = tc["expected_output"]

    if expected == "disease":
        passed = actual_output == "disease"
    elif expected == "healthy":
        passed = actual_output == "healthy"
    elif expected == "uncertain":
        passed = actual_output in ("uncertain", "no_result", "blurry_error", "detection_failed")
    else:
        passed = actual_output == expected

    elapsed = time.time() - start_time

    result = TestResult(
        app=app_display_name,
        test_id=tc["id"],
        description=tc["description"],
        images=tc["images"],
        expected_output=expected,
        expected_label=tc["expected_label"],
        actual_output=actual_output,
        actual_label=actual_label,
        passed=passed,
        category=tc["category"],
        execution_time_s=elapsed,
        error_message=error,
    )
    ReportCollector.add_result(result)

    status = "PASS" if passed else "FAIL"
    logger.info(
        "[%s] %s %s – expected=%s actual=%s label='%s'",
        status, app_display_name, tc["id"], expected, actual_output, actual_label,
    )
    return passed
