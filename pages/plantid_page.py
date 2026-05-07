"""
Plant.Id – Plant Identifier & Care (iOS) page object.

Flow:
  1. Home screen → tap the scan / identify button
  2. Tap "Choose from Library"
  3. Select the test image from iOS photo picker
  4. Plant.Id identifies plant → navigate to "Health Assessment" / disease tab
  5. Read the disease name shown

LOCATORS: All "# UPDATE" values must be confirmed with Appium Inspector.
"""

import logging
import time

from appium.webdriver.common.appiumby import AppiumBy

from pages.base_page import BasePage, Locator

logger = logging.getLogger(__name__)


class PlantIdHomePage(BasePage):
    # ── UPDATE ──────────────────────────────────────────────────────────────
    IDENTIFY_BTN:  Locator = (AppiumBy.ACCESSIBILITY_ID, "Identify")             # UPDATE
    CAMERA_BTN:    Locator = (AppiumBy.XPATH,
                               '//XCUIElementTypeButton[@name="camera"]')         # UPDATE
    # ────────────────────────────────────────────────────────────────────────

    def tap_identify(self) -> "PlantIdScanPage":
        for locator in [self.IDENTIFY_BTN, self.CAMERA_BTN]:
            if self.is_visible(locator, timeout=5):
                self.tap(locator)
                logger.info("Plant.Id: tapped identify button")
                return PlantIdScanPage(self.driver)
        raise RuntimeError(
            "Could not find the Identify button. Update locator in plantid_page.py."
        )


class PlantIdScanPage(BasePage):
    # ── UPDATE ──────────────────────────────────────────────────────────────
    GALLERY_BTN:  Locator = (AppiumBy.ACCESSIBILITY_ID, "Choose from Library")   # UPDATE
    PICKER_DONE:  Locator = (AppiumBy.XPATH,
                              '//XCUIElementTypeButton[@name="Done"]')            # UPDATE
    IDENTIFY_SUBMIT: Locator = (AppiumBy.ACCESSIBILITY_ID, "Identify Plant")     # UPDATE
    # ────────────────────────────────────────────────────────────────────────

    def open_gallery(self) -> None:
        if self.is_visible(self.GALLERY_BTN, timeout=10):
            self.tap(self.GALLERY_BTN)
        else:
            lib_xpath = (AppiumBy.XPATH,
                         '//XCUIElementTypeButton[contains(@name,"Library") '
                         'or contains(@name,"Album")]')
            self.tap(lib_xpath, timeout=10)
        self.dismiss_permission_dialog_ios()
        time.sleep(1)

    def select_photo(self, photo_index: int = 0) -> None:
        self.open_gallery()
        self.select_photo_from_gallery_ios(photo_index=photo_index)
        if self.is_visible(self.PICKER_DONE, timeout=5):
            self.tap(self.PICKER_DONE)
        time.sleep(1)

    def submit_for_identification(self) -> "PlantIdResultPage":
        if self.is_visible(self.IDENTIFY_SUBMIT, timeout=10):
            self.tap(self.IDENTIFY_SUBMIT)
        logger.info("Plant.Id: submitted for identification")
        return PlantIdResultPage(self.driver)


class PlantIdResultPage(BasePage):
    # ── UPDATE ──────────────────────────────────────────────────────────────
    # Tab or section for disease/health assessment
    HEALTH_TAB:    Locator = (AppiumBy.ACCESSIBILITY_ID, "Health")               # UPDATE
    DISEASE_TAB:   Locator = (AppiumBy.ACCESSIBILITY_ID, "Diseases")             # UPDATE

    # Disease label on result card
    DISEASE_LABEL: Locator = (AppiumBy.XPATH,
                               '//XCUIElementTypeStaticText[contains(@name,"Blight") '
                               'or contains(@name,"Spot") '
                               'or contains(@name,"Rust") '
                               'or contains(@name,"disease") '
                               'or contains(@name,"mildew")]')                    # UPDATE
    HEALTHY_LABEL: Locator = (AppiumBy.XPATH,
                               '//XCUIElementTypeStaticText[@name="Healthy"]')   # UPDATE
    CONFIDENCE:    Locator = (AppiumBy.ACCESSIBILITY_ID, "Confidence")           # UPDATE
    TREATMENT_BTN: Locator = (AppiumBy.ACCESSIBILITY_ID, "Treatment")            # UPDATE
    NOT_PLANT_MSG: Locator = (AppiumBy.XPATH,
                               '//XCUIElementTypeStaticText[contains(@name,"not a plant") '
                               'or contains(@name,"No plant")]')                  # UPDATE
    # ────────────────────────────────────────────────────────────────────────

    def navigate_to_health_tab(self) -> None:
        """Plant.Id separates plant ID and health assessment — navigate to health."""
        for locator in [self.HEALTH_TAB, self.DISEASE_TAB]:
            if self.is_visible(locator, timeout=8):
                self.tap(locator)
                time.sleep(1)
                return

    def get_diagnosis(self, timeout: int = 60) -> str:
        """
        Navigate to the health/disease section and read the result.

        Returns: "disease", "healthy", "uncertain"
        """
        time.sleep(3)
        self.navigate_to_health_tab()

        if self.is_visible(self.NOT_PLANT_MSG, timeout=5):
            logger.info("Plant.Id: not-a-plant rejection shown")
            return "uncertain"

        if self.is_visible(self.DISEASE_LABEL, timeout=timeout):
            raw = self.get_text(self.DISEASE_LABEL).lower()
            logger.info("Plant.Id disease label: %s", raw)
            if "healthy" in raw:
                return "healthy"
            return "disease"

        if self.is_visible(self.HEALTHY_LABEL, timeout=5):
            logger.info("Plant.Id: Healthy")
            return "healthy"

        logger.warning("Plant.Id: no recognisable result")
        return "uncertain"

    def get_disease_label(self) -> str:
        """Return the exact disease label text."""
        if self.is_visible(self.DISEASE_LABEL, timeout=10):
            return self.get_text(self.DISEASE_LABEL)
        if self.is_visible(self.HEALTHY_LABEL, timeout=5):
            return self.get_text(self.HEALTHY_LABEL)
        return ""

    def has_treatment_guidance(self) -> bool:
        return self.is_visible(self.TREATMENT_BTN, timeout=5)

    def submit_photo_and_get_diagnosis(self, photo_index: int = 0) -> tuple[str, str]:
        """Full flow from scan page: select → submit → return (type, label)."""
        scan_page = PlantIdScanPage(self.driver)
        scan_page.select_photo(photo_index=photo_index)
        scan_page.submit_for_identification()
        time.sleep(2)
        diagnosis = self.get_diagnosis()
        label = self.get_disease_label()
        return diagnosis, label
