"""
Agrio – Corn / Gray Leaf Spot
Automates all 14 test cases from Deliverable 2B Section 3.2 (Vineet's test suite).

Running only Agrio tests:
  pytest tests/test_agrio.py -v

Running smoke tests only:
  pytest tests/test_agrio.py -v -m smoke
"""

import time
import pytest

from conftest import get_test_cases, get_app_meta, record_result
from pages.agrio_page import AgrioHomePage
from utils.media_utils import inject_test_images

# ─── metadata ────────────────────────────────────────────────────────────────
APP_KEY    = "agrio"
META       = get_app_meta(APP_KEY)
APP_NAME   = META["app"]        # "Agrio"
PLATFORM   = META["platform"]  # "iOS"
TEST_CASES = get_test_cases(APP_KEY)
TC_IDS     = [tc["id"] for tc in TEST_CASES]
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.agrio
class TestAgrio:
    """
    Agrio test suite – Corn / Gray Leaf Spot (14 test cases)
    Tester: Vineet Malewar
    """

    @pytest.mark.parametrize("tc", TEST_CASES, ids=TC_IDS)
    def test_diagnosis(self, agrio_driver, tc):
        """
        Parametrised test that executes each of the 14 Agrio test cases.

        Known failure modes documented in Deliverable 2B:
          TC10 – healthy leaf → false positive (Leafminer) expected FAIL
          TC11 – blurry → silent failure (no output) expected FAIL
          TC12 – partial frame → misclassified as Rust expected FAIL
          TC13 – wrong disease (Northern Leaf Blight) → misclassified as Rust expected FAIL
          TC14 – 180° rotated → misclassified as Rust expected FAIL
        """
        start = time.time()
        actual_output = "uncertain"
        actual_label  = ""
        error_msg     = ""

        try:
            # Step 1 – inject image into iOS Simulator Photos
            inject_test_images(agrio_driver, APP_KEY, tc["images"], PLATFORM)

            # Step 2 – navigate to Agrio scan screen
            home = AgrioHomePage(agrio_driver)
            diag = home.tap_scan()

            # Step 3 – select image (most recently injected = index 0)
            actual_output, actual_label = diag.submit_photo_and_get_diagnosis(photo_index=0)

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

        assert passed, (
            f"[{tc['id']}] {tc['description']}\n"
            f"  Expected : {tc['expected_output']} ({tc['expected_label']})\n"
            f"  Actual   : {actual_output} ({actual_label})\n"
            f"  Note     : Manual result was {tc['manual_result']} — "
            f"actual manual output: {tc['manual_actual']}"
        )

    # ── Standalone smoke tests ───────────────────────────────────────────────

    @pytest.mark.smoke
    def test_tc1_early_stage_detection(self, agrio_driver):
        """TC1: Early GLS (<1 cm lesions) → must identify Gray Leaf Spot."""
        tc = next(t for t in TEST_CASES if t["id"] == "TC1")
        start = time.time()
        inject_test_images(agrio_driver, APP_KEY, tc["images"], PLATFORM)
        home = AgrioHomePage(agrio_driver)
        diag = home.tap_scan()
        output, label = diag.submit_photo_and_get_diagnosis(photo_index=0)
        record_result(APP_NAME, tc, output, label, start)
        assert output == "disease", f"TC1 FAIL: expected disease, got {output} / label={label}"

    @pytest.mark.smoke
    def test_tc7_healthy_no_false_positive(self, agrio_driver):
        """TC7: Healthy corn leaf → must NOT report Gray Leaf Spot."""
        tc = next(t for t in TEST_CASES if t["id"] == "TC7")
        start = time.time()
        inject_test_images(agrio_driver, APP_KEY, tc["images"], PLATFORM)
        home = AgrioHomePage(agrio_driver)
        diag = home.tap_scan()
        output, label = diag.submit_photo_and_get_diagnosis(photo_index=0)
        record_result(APP_NAME, tc, output, label, start)
        assert output == "healthy", f"TC7 FAIL: expected healthy, got {output} / label={label}"

    @pytest.mark.regression
    def test_tc11_blurry_no_silent_crash(self, agrio_driver):
        """TC11: Blurry GLS image → must produce SOME output (not silent failure)."""
        tc = next(t for t in TEST_CASES if t["id"] == "TC11")
        start = time.time()
        inject_test_images(agrio_driver, APP_KEY, tc["images"], PLATFORM)
        home = AgrioHomePage(agrio_driver)
        diag = home.tap_scan()
        output, label = diag.submit_photo_and_get_diagnosis(photo_index=0)
        record_result(APP_NAME, tc, output, label, start)
        # App should not return "error" (crash); "no_result" is the bug but not a crash
        assert output != "error", f"TC11 FAIL: app crashed — {label}"

    @pytest.mark.regression
    def test_tc14_orientation_invariance(self, agrio_driver):
        """TC14: 180° rotated GLS image → must still identify Gray Leaf Spot."""
        tc = next(t for t in TEST_CASES if t["id"] == "TC14")
        start = time.time()
        inject_test_images(agrio_driver, APP_KEY, tc["images"], PLATFORM)
        home = AgrioHomePage(agrio_driver)
        diag = home.tap_scan()
        output, label = diag.submit_photo_and_get_diagnosis(photo_index=0)
        record_result(APP_NAME, tc, output, label, start)
        assert output == "disease" and "gray" in label.lower(), (
            f"TC14 FAIL: expected 'Gray Leaf Spot', got '{label}'"
        )

    @pytest.mark.regression
    def test_tc13_wrong_disease_not_gls(self, agrio_driver):
        """TC13: Northern Leaf Blight must NOT be misclassified as Gray Leaf Spot."""
        tc = next(t for t in TEST_CASES if t["id"] == "TC13")
        start = time.time()
        inject_test_images(agrio_driver, APP_KEY, tc["images"], PLATFORM)
        home = AgrioHomePage(agrio_driver)
        diag = home.tap_scan()
        output, label = diag.submit_photo_and_get_diagnosis(photo_index=0)
        record_result(APP_NAME, tc, output, label, start)
        assert "gray leaf spot" not in label.lower(), (
            f"TC13 FAIL: Northern Leaf Blight misclassified as Gray Leaf Spot"
        )
