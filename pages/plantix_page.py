"""
Plantix – Plant Disease Detection (Android) page object.
Locators verified live against com.peat.GartenBank on emulator-5554 (API 36).

Actual flow:
  1. MainActivity       → tap take_picture_button
  2. CameraActivity     → tap camera_gallery_button
  3. PickActivity (DocumentsUI) → scroll to file row → click row item
  4. CameraActivity     → image loads in camera_result_image → tap camera_capture_button
  5. DiagnosisActivity  → scrollable list of possible disease cards; read 'name' TextViews

Result mapping  (what Plantix shows → what we return):
  disease names found       → ("disease", first_name)
  "Healthy" / no-disease    → ("healthy", "Healthy")
  "Unknown Disease"         → ("uncertain", "Unknown Disease")
  blurry / detection failed → ("uncertain", "<message>")
  nothing found             → ("uncertain", "")
"""

import logging
import time

from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import TimeoutException, WebDriverException

from pages.base_page import BasePage, Locator

logger = logging.getLogger(__name__)

PKG = "com.peat.GartenBank"

# Text fragments Plantix uses to signal no disease
_HEALTHY_KEYWORDS  = ["no disease", "healthy", "no problem", "no diseases found", "plant looks healthy"]
# Text fragments Plantix uses when it cannot make a diagnosis
_UNKNOWN_KEYWORDS  = ["unknown", "not sure", "cannot identify", "uncertain"]
# Text fragments for image-quality failures shown on CameraActivity
_QUALITY_KEYWORDS  = ["blurry", "unclear", "too dark", "detection failed", "please retake"]


class PlantixHomePage(BasePage):
    TAKE_PICTURE_BTN: Locator = (AppiumBy.ID, f"{PKG}:id/take_picture_button")

    def tap_scan(self) -> "PlantixCameraPage":
        self.tap(self.TAKE_PICTURE_BTN, timeout=15)
        logger.info("Plantix: tapped Take a picture")
        return PlantixCameraPage(self.driver)


class PlantixCameraPage(BasePage):
    GALLERY_BTN:   Locator = (AppiumBy.ID, f"{PKG}:id/camera_gallery_button")
    CAPTURE_BTN:   Locator = (AppiumBy.ID, f"{PKG}:id/camera_capture_button")
    RESULT_IMAGE:  Locator = (AppiumBy.ID, f"{PKG}:id/camera_result_image")

    def open_gallery(self) -> "PlantixPickerPage":
        self.tap(self.GALLERY_BTN, timeout=15)
        time.sleep(3)   # let PickActivity populate its file list
        logger.info("Plantix: opened gallery picker")
        return PlantixPickerPage(self.driver)

    def submit_loaded_image(self) -> "PlantixDiagnosisPage":
        """Wait for image to load into camera frame, then submit for AI diagnosis."""
        self.find(self.RESULT_IMAGE, timeout=15)
        time.sleep(1)
        self.tap(self.CAPTURE_BTN, timeout=10)
        logger.info("Plantix: submitted image for diagnosis")
        return PlantixDiagnosisPage(self.driver)

    def get_quality_error(self) -> str:
        """Return any image-quality error message shown on CameraActivity, or ''."""
        try:
            src = self.driver.page_source.lower()
            for kw in _QUALITY_KEYWORDS:
                if kw in src:
                    return kw
        except Exception:
            pass
        return ""


class PlantixPickerPage(BasePage):
    def select_file(self, filename: str) -> "PlantixCameraPage":
        """
        Select a file from the Android DocumentsUI picker.

        Each grid item has TWO elements:
          • Row item:    content-desc = "TC1.jpg, 89 kB, 5:05 PM"  ← selects file (what we want)
          • Preview icon: content-desc = "Preview the file TC1.jpg" ← opens full-screen preview (wrong)

        We target the ROW ITEM whose description STARTS WITH "<filename>,"
        so we never accidentally tap the preview icon.
        UiScrollable ensures we reach files that are off-screen.
        """
        self.driver.find_element(
            AppiumBy.ANDROID_UIAUTOMATOR,
            'new UiScrollable(new UiSelector()'
            '.resourceId("com.google.android.documentsui:id/dir_list"))'
            f'.scrollIntoView(new UiSelector().descriptionStartsWith("{filename},"))',
        ).click()
        logger.info("Plantix: selected row item for %s", filename)
        time.sleep(1)
        return PlantixCameraPage(self.driver)


class PlantixDiagnosisPage(BasePage):
    DISEASE_NAME: Locator = (AppiumBy.ID, f"{PKG}:id/name")

    def get_all_disease_names(self, timeout: int = 60) -> list[str]:
        """
        Wait for DiagnosisActivity and collect every disease name shown.
        Returns an empty list if the screen never loads or no names appear.
        """
        try:
            self.find(self.DISEASE_NAME, timeout=timeout)
        except TimeoutException:
            return []

        time.sleep(1)
        names, seen = [], set()
        for _ in range(5):          # scroll through up to 5 screenfuls
            for el in self.driver.find_elements(*self.DISEASE_NAME):
                t = (el.text or "").strip()
                if t and t not in seen:
                    names.append(t)
                    seen.add(t)
            self.swipe_up(distance=400)
            time.sleep(0.8)

        logger.info("Plantix diagnosis names: %s", names)
        return names

    def get_full_page_text(self) -> str:
        """Return lowercased full page source text for keyword scanning."""
        try:
            from xml.etree.ElementTree import fromstring
            src = self.driver.page_source
            return " ".join(
                el.attrib.get("text", "") for el in fromstring(src).iter()
            ).lower()
        except Exception:
            return ""

    def get_diagnosis(self, timeout: int = 60) -> tuple[str, str]:
        """
        Read whatever Plantix shows after submitting an image and map it to a
        standardised (output_type, label) pair.

        output_type  label example          When
        -----------  -------------------    ---------------------------------
        "disease"    "Early Blight"         One or more disease cards shown
        "healthy"    "Healthy"              No disease found / plant looks healthy
        "uncertain"  "Unknown Disease"      App shows unknown / blurry / failed
        "uncertain"  ""                     Nothing recognisable on screen
        """
        # ── Try DiagnosisActivity first ───────────────────────────────────
        names = self.get_all_disease_names(timeout=timeout)

        if names:
            combined = " ".join(names).lower()
            # All names indicate healthy
            if all(any(h in n.lower() for h in _HEALTHY_KEYWORDS) for n in names):
                return "healthy", names[0]
            # Any name indicates unknown/uncertain
            if any(any(u in n.lower() for u in _UNKNOWN_KEYWORDS) for n in names):
                return "uncertain", names[0]
            # Normal disease result
            return "disease", names[0]

        # ── Fallback: scan full page text ─────────────────────────────────
        page_text = self.get_full_page_text()

        if any(h in page_text for h in _HEALTHY_KEYWORDS):
            return "healthy", "Healthy"

        if any(u in page_text for u in _UNKNOWN_KEYWORDS):
            return "uncertain", "Unknown Disease"

        if any(q in page_text for q in _QUALITY_KEYWORDS):
            return "uncertain", "Image quality failure"

        logger.warning("Plantix: no recognisable result on screen")
        return "uncertain", ""


class PlantixFlow:
    """
    Full Plantix upload → diagnosis flow for a single image.

    Always returns (output_type, label) — never raises.
    If any step fails, returns ("uncertain", "<error summary>") so the
    test can still be recorded and compared against the expected outcome.
    """

    def __init__(self, driver):
        self.driver = driver

    def run(self, filename: str) -> tuple[str, str]:
        try:
            home   = PlantixHomePage(self.driver)
            camera = home.tap_scan()
            picker = camera.open_gallery()
            camera = picker.select_file(filename)
            diag   = camera.submit_loaded_image()

            # Check for image-quality failure on CameraActivity before leaving it
            quality_err = camera.get_quality_error()
            if quality_err:
                return "uncertain", f"Quality error: {quality_err}"

            return diag.get_diagnosis(timeout=60)

        except (TimeoutException, WebDriverException) as exc:
            # Network/timeout — read whatever is on screen right now
            logger.warning("Plantix flow exception: %s", exc)
            try:
                diag_page = PlantixDiagnosisPage(self.driver)
                page_text = diag_page.get_full_page_text()
                if any(h in page_text for h in _HEALTHY_KEYWORDS):
                    return "healthy", "Healthy"
                if any(u in page_text for u in _UNKNOWN_KEYWORDS):
                    return "uncertain", "Unknown Disease"
                if any(q in page_text for q in _QUALITY_KEYWORDS):
                    return "uncertain", "Image quality failure"
            except Exception:
                pass
            return "uncertain", str(exc)[:120]

        except Exception as exc:
            logger.error("Plantix unexpected error: %s", exc)
            return "uncertain", f"Unexpected: {str(exc)[:120]}"
