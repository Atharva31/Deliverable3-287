"""
Plantix – Potato / Late Blight  (Android)
13 test cases from Deliverable 2B – fully automated via real device locators.

Run all:   pytest tests/test_plantix.py -v
Run smoke: pytest tests/test_plantix.py -v -m smoke
"""

import time
import subprocess
from pathlib import Path

import pytest

from conftest import get_test_cases, get_app_meta, record_result
from pages.plantix_page import PlantixFlow
from utils.media_utils import ADB, ANDROID_DEST_DIR, _image_path

APP_KEY    = "plantix"
META       = get_app_meta(APP_KEY)
APP_NAME   = META["app"]
PLATFORM   = META["platform"]
TEST_CASES = get_test_cases(APP_KEY)
TC_IDS     = [tc["id"] for tc in TEST_CASES]

PKG = "com.peat.GartenBank"


def push_image(filename: str) -> None:
    """Push one image to the emulator via adb and trigger media scan."""
    path = _image_path(APP_KEY, filename)
    dest = f"{ANDROID_DEST_DIR}/{filename}"
    subprocess.run([ADB, "shell", "mkdir", "-p", ANDROID_DEST_DIR], check=True)
    subprocess.run([ADB, "push", str(path), dest], check=True, capture_output=True)
    subprocess.run([ADB, "shell", "am", "broadcast",
                    "-a", "android.intent.action.MEDIA_SCANNER_SCAN_FILE",
                    "-d", f"file://{dest}"], check=True, capture_output=True)



@pytest.mark.plantix
class TestPlantix:
    """
    Plantix – Potato / Late Blight (13 test cases)
    Tester: Maitreya Umesh Patankar
    """

    @pytest.mark.parametrize("tc", TEST_CASES, ids=TC_IDS)
    def test_diagnosis(self, plantix_driver, tc):
        start = time.time()
        actual_output = "uncertain"
        actual_label  = ""
        error_msg     = ""

        try:
            filename = tc["images"][0]
            push_image(filename)
            time.sleep(3)           # let media scanner index the file

            flow = PlantixFlow(plantix_driver)
            actual_output, actual_label = flow.run(filename)

        except Exception as exc:
            error_msg     = str(exc)
            actual_output = "error"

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
            f"  Manual   : {tc['manual_result']} — {tc['manual_actual']}"
        )

    # ── Targeted smoke tests ─────────────────────────────────────────────

    @pytest.mark.smoke
    def test_tc1_early_blight_detected(self, plantix_driver):
        """TC1: Early Late Blight → must return disease."""
        tc = next(t for t in TEST_CASES if t["id"] == "TC1")
        push_image(tc["images"][0]); time.sleep(3)
        output, label = PlantixFlow(plantix_driver).run(tc["images"][0])
        record_result(APP_NAME, tc, output, label, time.time())
        assert output == "disease", f"TC1 FAIL: got {output} / {label}"

    @pytest.mark.smoke
    def test_tc7_healthy_no_false_positive(self, plantix_driver):
        """TC7: Healthy potato → must NOT report a disease."""
        tc = next(t for t in TEST_CASES if t["id"] == "TC7")
        push_image(tc["images"][0]); time.sleep(3)
        output, label = PlantixFlow(plantix_driver).run(tc["images"][0])
        record_result(APP_NAME, tc, output, label, time.time())
        assert output == "healthy", f"TC7 FAIL: got {output} / {label}"

    @pytest.mark.regression
    def test_tc9_blurry_no_crash(self, plantix_driver):
        """TC9: Blurry image → must return some output, not crash."""
        tc = next(t for t in TEST_CASES if t["id"] == "TC9")
        push_image(tc["images"][0]); time.sleep(3)
        output, label = PlantixFlow(plantix_driver).run(tc["images"][0])
        record_result(APP_NAME, tc, output, label, time.time())
        assert output != "error", f"TC9: app crashed on blurry image"

    @pytest.mark.regression
    def test_tc11_wrong_disease_not_late_blight(self, plantix_driver):
        """TC11: Early Blight image → must NOT confidently say Late Blight."""
        tc = next(t for t in TEST_CASES if t["id"] == "TC11")
        push_image(tc["images"][0]); time.sleep(3)
        output, label = PlantixFlow(plantix_driver).run(tc["images"][0])
        record_result(APP_NAME, tc, output, label, time.time())
        assert "late blight" not in label.lower(), (
            f"TC11: Early Blight misclassified as Late Blight — {label}"
        )
