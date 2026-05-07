"""
Agrio – Crop Disease Scanner (iOS) page object.

Flow:
  1. Home screen → tap "Scan" or camera icon
  2. Tap "Choose from Library"
  3. Select the test image from iOS photo picker
  4. Agrio analyses and shows result overlay / result screen
  5. Read disease label text

LOCATORS: All "# UPDATE" values must be confirmed with Appium Inspector.
"""

import logging
import time

from appium.webdriver.common.appiumby import AppiumBy

from pages.base_page import BasePage, Locator

logger = logging.getLogger(__name__)


class AgrioHomePage(BasePage):
    # ── UPDATE ──────────────────────────────────────────────────────────────
    SCAN_BTN:    Locator = (AppiumBy.ACCESSIBILITY_ID, "Scan")                   # UPDATE
    CAMERA_ICON: Locator = (AppiumBy.XPATH,
                             '//XCUIElementTypeButton[@name="camera"]')           # UPDATE
    # ────────────────────────────────────────────────────────────────────────

    def tap_scan(self) -> "AgrioDiagnosisPage":
        for locator in [self.SCAN_BTN, self.CAMERA_ICON]:
            if self.is_visible(locator, timeout=5):
                self.tap(locator)
                logger.info("Agrio: tapped scan button")
                return AgrioDiagnosisPage(self.driver)
        raise RuntimeError(
            "Could not find the Scan button. Update SCAN_BTN locator in agrio_page.py."
        )


class AgrioDiagnosisPage(BasePage):
    # ── UPDATE ──────────────────────────────────────────────────────────────
    LIBRARY_BTN:  Locator = (AppiumBy.ACCESSIBILITY_ID, "Photo Library")         # UPDATE
    PICKER_DONE:  Locator = (AppiumBy.XPATH,
                              '//XCUIElementTypeButton[@name="Done"]')            # UPDATE

    # Result screen
    RESULT_LABEL: Locator = (AppiumBy.XPATH,
                              '//XCUIElementTypeStaticText[contains(@name,"Gray") '
                              'or contains(@name,"Spot") '
                              'or contains(@name,"Rust") '
                              'or contains(@name,"Blight") '
                              'or contains(@name,"Healthy") '
                              'or contains(@name,"Leafminer")]')                  # UPDATE
    DISEASE_TITLE: Locator = (AppiumBy.ACCESSIBILITY_ID, "Disease Title")        # UPDATE
    HEALTHY_LABEL: Locator = (AppiumBy.XPATH,
                               '//XCUIElementTypeStaticText[@name="Healthy"]')   # UPDATE
    NO_RESULT_MSG: Locator = (AppiumBy.XPATH,
                               '//XCUIElementTypeStaticText[contains(@name,"recogni") '
                               'or contains(@name,"failed") '
                               'or contains(@name,"unclear")]')                   # UPDATE
    # ────────────────────────────────────────────────────────────────────────

    def open_library(self) -> None:
        if self.is_visible(self.LIBRARY_BTN, timeout=10):
            self.tap(self.LIBRARY_BTN)
        else:
            library_fallback = (AppiumBy.XPATH,
                                '//XCUIElementTypeButton[contains(@name,"Library") '
                                'or contains(@name,"Album") '
                                'or contains(@name,"Gallery")]')
            self.tap(library_fallback, timeout=10)
        self.dismiss_permission_dialog_ios()
        time.sleep(1)

    def select_photo(self, photo_index: int = 0) -> None:
        self.open_library()
        self.select_photo_from_gallery_ios(photo_index=photo_index)
        if self.is_visible(self.PICKER_DONE, timeout=5):
            self.tap(self.PICKER_DONE)
        time.sleep(1)

    def get_diagnosis(self, timeout: int = 60) -> str:
        """
        Read the top diagnosis from Agrio's result overlay.

        Returns: "disease", "healthy", "no_result", "uncertain"
        """
        time.sleep(3)

        if self.is_visible(self.NO_RESULT_MSG, timeout=5):
            logger.info("Agrio: no result / recognition failure")
            return "no_result"

        if self.is_visible(self.HEALTHY_LABEL, timeout=5):
            logger.info("Agrio: Healthy")
            return "healthy"

        if self.is_visible(self.RESULT_LABEL, timeout=timeout):
            raw = self.get_text(self.RESULT_LABEL).lower()
            logger.info("Agrio result text: %s", raw)
            if "healthy" in raw:
                return "healthy"
            if raw:
                return "disease"

        logger.warning("Agrio: no recognisable diagnosis")
        return "uncertain"

    def get_disease_label(self) -> str:
        """Return the exact label text shown in the Agrio result."""
        if self.is_visible(self.RESULT_LABEL, timeout=10):
            return self.get_text(self.RESULT_LABEL)
        if self.is_visible(self.DISEASE_TITLE, timeout=5):
            return self.get_text(self.DISEASE_TITLE)
        return ""

    def submit_photo_and_get_diagnosis(self, photo_index: int = 0) -> tuple[str, str]:
        """Select photo → return (diagnosis_type, label_text)."""
        self.select_photo(photo_index=photo_index)
        diagnosis = self.get_diagnosis()
        label = self.get_disease_label()
        return diagnosis, label
