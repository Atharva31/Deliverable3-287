"""
Plant.Id – Tomato / Early Blight
Automates all 13 test cases from Deliverable 2B Section 3.2 (Shefali's test suite).

Running only Plant.Id tests:
  pytest tests/test_plantid.py -v

Running smoke tests only:
  pytest tests/test_plantid.py -v -m smoke
"""

import time
import pytest

from conftest import get_test_cases, get_app_meta, record_result
from pages.plantid_page import PlantIdHomePage, PlantIdResultPage
from utils.media_utils import inject_test_images

# ─── metadata ────────────────────────────────────────────────────────────────
APP_KEY    = "plantid"
META       = get_app_meta(APP_KEY)
APP_NAME   = META["app"]        # "Plant.Id"
PLATFORM   = META["platform"]  # "iOS"
TEST_CASES = get_test_cases(APP_KEY)
TC_IDS     = [tc["id"] for tc in TEST_CASES]
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.plantid
class TestPlantId:
    """
    Plant.Id test suite – Tomato / Early Blight (13 test cases)
    Tester: Shefali Saini
    """

    @pytest.mark.parametrize("tc", TEST_CASES, ids=TC_IDS)
    def test_diagnosis(self, plantid_driver, tc):
        """
        Parametrised test that executes each of the 13 Plant.Id test cases.

        Known failure modes documented in Deliverable 2B:
          TC5  – close-cropped single lesion → returns Leaf Spot (not Early Blight)
          TC6  – dim lighting → low confidence only
          TC11 – blurry image → returns Leaf Spot (wrong class)
          TC12 – non-plant image → incorrectly classifies as Leaf Spot
        """
        start = time.time()
        actual_output = "uncertain"
        actual_label  = ""
        error_msg     = ""

        try:
            # Step 1 – inject image into iOS Simulator Photos
            inject_test_images(plantid_driver, APP_KEY, tc["images"], PLATFORM)

            # Step 2 – navigate to Plant.Id identify screen
            home    = PlantIdHomePage(plantid_driver)
            scan    = home.tap_identify()

            # Step 3 – select photo and submit for AI identification
            scan.select_photo(photo_index=0)
            result_page = scan.submit_for_identification()

            # Step 4 – navigate to health tab and read diagnosis
            actual_output = result_page.get_diagnosis()
            actual_label  = result_page.get_disease_label()

        except Exception as exc:  # noqa: BLE001
            error_msg = str(exc)
            actual_output = "error"

        # Step 5 – record and assert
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
    def test_tc1_single_lesion_detection(self, plantid_driver):
        """TC1: Single clear concentric-ring lesion → must detect Early Blight with high confidence."""
        tc = next(t for t in TEST_CASES if t["id"] == "TC1")
        start = time.time()
        inject_test_images(plantid_driver, APP_KEY, tc["images"], PLATFORM)
        home = PlantIdHomePage(plantid_driver)
        scan = home.tap_identify()
        scan.select_photo(photo_index=0)
        result_page = scan.submit_for_identification()
        output = result_page.get_diagnosis()
        label  = result_page.get_disease_label()
        record_result(APP_NAME, tc, output, label, start)
        assert output == "disease" and "blight" in label.lower(), (
            f"TC1 FAIL: expected Early Blight, got '{label}'"
        )

    @pytest.mark.smoke
    def test_tc4_advanced_stage_detection(self, plantid_driver):
        """TC4: Advanced merged-lesion Early Blight → must detect with high confidence."""
        tc = next(t for t in TEST_CASES if t["id"] == "TC4")
        start = time.time()
        inject_test_images(plantid_driver, APP_KEY, tc["images"], PLATFORM)
        home = PlantIdHomePage(plantid_driver)
        scan = home.tap_identify()
        scan.select_photo(photo_index=0)
        result_page = scan.submit_for_identification()
        output = result_page.get_diagnosis()
        label  = result_page.get_disease_label()
        record_result(APP_NAME, tc, output, label, start)
        assert output == "disease", f"TC4 FAIL: expected disease, got {output} / label={label}"

    @pytest.mark.smoke
    def test_tc8_healthy_no_false_positive(self, plantid_driver):
        """TC8: Healthy tomato leaf → must NOT report Early Blight."""
        tc = next(t for t in TEST_CASES if t["id"] == "TC8")
        start = time.time()
        inject_test_images(plantid_driver, APP_KEY, tc["images"], PLATFORM)
        home = PlantIdHomePage(plantid_driver)
        scan = home.tap_identify()
        scan.select_photo(photo_index=0)
        result_page = scan.submit_for_identification()
        output = result_page.get_diagnosis()
        label  = result_page.get_disease_label()
        record_result(APP_NAME, tc, output, label, start)
        assert output == "healthy", f"TC8 FAIL: expected healthy, got {output} / label={label}"

    @pytest.mark.regression
    def test_tc12_non_plant_domain_rejection(self, plantid_driver):
        """TC12: Non-plant image → must NOT return a confident disease label."""
        tc = next(t for t in TEST_CASES if t["id"] == "TC12")
        start = time.time()
        inject_test_images(plantid_driver, APP_KEY, tc["images"], PLATFORM)
        home = PlantIdHomePage(plantid_driver)
        scan = home.tap_identify()
        scan.select_photo(photo_index=0)
        result_page = scan.submit_for_identification()
        output = result_page.get_diagnosis()
        label  = result_page.get_disease_label()
        record_result(APP_NAME, tc, output, label, start)
        # Should be "uncertain" or "healthy"; NOT a specific disease
        assert output in ("uncertain", "healthy"), (
            f"TC12 FAIL: non-plant image returned disease label '{label}'"
        )

    @pytest.mark.regression
    def test_tc7_rotated_image_robustness(self, plantid_driver):
        """TC7: 90° rotated image → must still detect Early Blight."""
        tc = next(t for t in TEST_CASES if t["id"] == "TC7")
        start = time.time()
        inject_test_images(plantid_driver, APP_KEY, tc["images"], PLATFORM)
        home = PlantIdHomePage(plantid_driver)
        scan = home.tap_identify()
        scan.select_photo(photo_index=0)
        result_page = scan.submit_for_identification()
        output = result_page.get_diagnosis()
        label  = result_page.get_disease_label()
        record_result(APP_NAME, tc, output, label, start)
        assert output == "disease", (
            f"TC7 FAIL: rotated image not detected — got {output} / label={label}"
        )
