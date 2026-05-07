"""
Plantix – Potato / Late Blight
Automates all 13 test cases from Deliverable 2B Section 3.2 (Maitreya's test suite).

Running only Plantix tests:
  pytest tests/test_plantix.py -v

Running smoke tests only:
  pytest tests/test_plantix.py -v -m smoke
"""

import time
import pytest

from conftest import get_test_cases, get_app_meta, record_result
from pages.plantix_page import PlantixHomePage
from utils.media_utils import inject_test_images

# ─── metadata ────────────────────────────────────────────────────────────────
APP_KEY    = "plantix"
META       = get_app_meta(APP_KEY)
APP_NAME   = META["app"]        # "Plantix"
PLATFORM   = META["platform"]  # "Android"
TEST_CASES = get_test_cases(APP_KEY)
TC_IDS     = [tc["id"] for tc in TEST_CASES]
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.plantix
class TestPlantix:
    """
    Plantix test suite – Potato / Late Blight (13 test cases)
    Tester: Maitreya Umesh Patankar
    """

    @pytest.mark.parametrize("tc", TEST_CASES, ids=TC_IDS)
    def test_diagnosis(self, plantix_driver, tc):
        """
        Parametrised test that executes each of the 13 Plantix test cases.

        Special cases handled:
          TC9  – blurry image → expected "blurry_error" (no diagnosis)
          TC10 – partial frame → expected detection failure
          TC11 – wrong disease (Early Blight) → expected "uncertain"/"unknown"
        """
        start = time.time()
        actual_output = "uncertain"
        actual_label  = ""
        error_msg     = ""

        try:
            # Step 1 – push image to Android emulator's Pictures folder
            inject_test_images(plantix_driver, APP_KEY, tc["images"], PLATFORM)

            # Step 2 – navigate: Home → select Potato → diagnosis page
            home         = PlantixHomePage(plantix_driver)
            crop_page    = home.tap_scan()
            diag_page    = crop_page.select_potato()

            # Step 3 – select the test image from gallery
            filename = tc["images"][0]
            actual_output, actual_label = diag_page.submit_image_and_get_diagnosis(filename)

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
    def test_tc1_early_stage_detection(self, plantix_driver):
        """TC1: Early Late Blight (<20% coverage) → must identify Late Blight."""
        tc = next(t for t in TEST_CASES if t["id"] == "TC1")
        start = time.time()
        inject_test_images(plantix_driver, APP_KEY, tc["images"], PLATFORM)
        home = PlantixHomePage(plantix_driver)
        crop = home.tap_scan()
        diag = crop.select_potato()
        output, label = diag.submit_image_and_get_diagnosis(tc["images"][0])
        record_result(APP_NAME, tc, output, label, start)
        assert output == "disease", f"TC1 FAIL: expected disease, got {output} / label={label}"

    @pytest.mark.smoke
    def test_tc7_healthy_no_false_positive(self, plantix_driver):
        """TC7: Healthy potato leaf → must NOT report Late Blight."""
        tc = next(t for t in TEST_CASES if t["id"] == "TC7")
        start = time.time()
        inject_test_images(plantix_driver, APP_KEY, tc["images"], PLATFORM)
        home = PlantixHomePage(plantix_driver)
        crop = home.tap_scan()
        diag = crop.select_potato()
        output, label = diag.submit_image_and_get_diagnosis(tc["images"][0])
        record_result(APP_NAME, tc, output, label, start)
        assert output == "healthy", f"TC7 FAIL: expected healthy, got {output}"

    @pytest.mark.regression
    def test_tc9_blurry_image_handling(self, plantix_driver):
        """TC9: Blurry image → expect graceful error (no silent crash)."""
        tc = next(t for t in TEST_CASES if t["id"] == "TC9")
        start = time.time()
        inject_test_images(plantix_driver, APP_KEY, tc["images"], PLATFORM)
        home = PlantixHomePage(plantix_driver)
        crop = home.tap_scan()
        diag = crop.select_potato()
        output, label = diag.submit_image_and_get_diagnosis(tc["images"][0])
        record_result(APP_NAME, tc, output, label, start)
        # Any outcome except silent crash ("error") is acceptable for this boundary case
        assert output != "error", f"TC9 FAIL: app crashed on blurry image — {label}"

    @pytest.mark.regression
    def test_tc11_wrong_disease_handling(self, plantix_driver):
        """TC11: Early Blight submitted to Late Blight workflow → should not misclassify."""
        tc = next(t for t in TEST_CASES if t["id"] == "TC11")
        start = time.time()
        inject_test_images(plantix_driver, APP_KEY, tc["images"], PLATFORM)
        home = PlantixHomePage(plantix_driver)
        crop = home.tap_scan()
        diag = crop.select_potato()
        output, label = diag.submit_image_and_get_diagnosis(tc["images"][0])
        record_result(APP_NAME, tc, output, label, start)
        # Must NOT confidently say "Late Blight" for an Early Blight image
        assert "late blight" not in label.lower(), (
            f"TC11 FAIL: Early Blight image misclassified as Late Blight — label={label}"
        )
