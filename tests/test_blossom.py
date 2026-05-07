"""
Blossom – Pepper / Bacterial Spot
Automates all 10 test cases from Deliverable 2B Section 3.2 (Atharva's test suite).

Each test case:
  1. Injects 3 test images into the iOS Simulator Photos library
  2. Navigates Blossom to the diagnosis screen
  3. Selects the 3 photos
  4. Submits for AI analysis
  5. Reads the result text
  6. Asserts against the expected output
  7. Records the result in ReportCollector for statistics

Running only Blossom tests:
  pytest tests/test_blossom.py -v

Running smoke tests only:
  pytest tests/test_blossom.py -v -m smoke
"""

import time
import pytest

from conftest import get_test_cases, get_app_meta, record_result
from pages.blossom_page import BlossomHomePage
from utils.media_utils import inject_test_images

# ─── metadata ────────────────────────────────────────────────────────────────
APP_KEY      = "blossom"
META         = get_app_meta(APP_KEY)
APP_NAME     = META["app"]          # "Blossom"
PLATFORM     = META["platform"]     # "iOS"
TEST_CASES   = get_test_cases(APP_KEY)
TC_IDS       = [tc["id"] for tc in TEST_CASES]
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.blossom
class TestBlossom:
    """
    Blossom test suite – Pepper / Bacterial Spot (10 test cases)
    Tester: Atharva Prasanna Mokashi
    """

    @pytest.mark.parametrize("tc", TEST_CASES, ids=TC_IDS)
    def test_diagnosis(self, blossom_driver, inject_images, tc):
        """
        Parametrised test that executes each of the 10 Blossom test cases.

        Test case categories:
          • positive        – expects disease detection
          • negative        – expects healthy result
          • image_quality   – degraded photo conditions
          • domain_rejection– wrong-plant inclusion
        """
        # Mark pytest markers defined in test data
        if "smoke" in tc.get("markers", []):
            pytest.mark.smoke.with_args()(lambda: None)()

        start = time.time()
        actual_output = "uncertain"
        actual_label  = ""
        error_msg     = ""

        try:
            # Step 1 – inject images into iOS Simulator Photos library
            inject_test_images(blossom_driver, APP_KEY, tc["images"], PLATFORM)

            # Step 2 – navigate to Blossom diagnosis screen
            home = BlossomHomePage(blossom_driver)
            diag = home.tap_diagnose()

            # Step 3 – select photos and run AI analysis
            actual_output = diag.submit_photos_and_get_diagnosis(tc["images"])
            actual_label  = actual_output  # Blossom shows simple text; label = type

        except Exception as exc:  # noqa: BLE001
            error_msg = str(exc)
            actual_output = "error"

        # Step 4 – record and assert
        passed = record_result(
            app_display_name=APP_NAME,
            tc=tc,
            actual_output=actual_output,
            actual_label=actual_label,
            start_time=start,
            error=error_msg,
        )

        # Pytest assertion so the test is marked PASSED/FAILED in the HTML report
        assert passed, (
            f"[{tc['id']}] {tc['description']}\n"
            f"  Expected : {tc['expected_output']} ({tc['expected_label']})\n"
            f"  Actual   : {actual_output} ({actual_label})\n"
            f"  Note     : Manual result was {tc['manual_result']} — "
            f"actual manual output: {tc['manual_actual']}"
        )

    # ── Standalone targeted tests (smoke) ────────────────────────────────────

    @pytest.mark.smoke
    def test_tc2_all_healthy_no_false_positive(self, blossom_driver, inject_images):
        """TC2: 3 healthy photos → must NOT trigger a false positive."""
        tc = next(t for t in TEST_CASES if t["id"] == "TC2")
        start = time.time()
        inject_test_images(blossom_driver, APP_KEY, tc["images"], PLATFORM)
        home = BlossomHomePage(blossom_driver)
        diag = home.tap_diagnose()
        result = diag.submit_photos_and_get_diagnosis(tc["images"])
        record_result(APP_NAME, tc, result, result, start)
        assert result == "healthy", f"TC2 FAIL: expected healthy, got {result}"

    @pytest.mark.smoke
    def test_tc6_all_severe_detection(self, blossom_driver, inject_images):
        """TC6: 3 severe diseased photos → must detect Bacterial Spot."""
        tc = next(t for t in TEST_CASES if t["id"] == "TC6")
        start = time.time()
        inject_test_images(blossom_driver, APP_KEY, tc["images"], PLATFORM)
        home = BlossomHomePage(blossom_driver)
        diag = home.tap_diagnose()
        result = diag.submit_photos_and_get_diagnosis(tc["images"])
        record_result(APP_NAME, tc, result, result, start)
        assert result == "disease", f"TC6 FAIL: expected disease, got {result}"
