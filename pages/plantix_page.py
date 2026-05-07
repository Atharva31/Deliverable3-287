"""
Plantix – Plant Disease Detection (Android) page object.

Flow:
  1. Home screen → tap the scan/camera FAB
  2. Select crop type → "Potato"
  3. Tap "Choose from Gallery"
  4. Select the test image
  5. Wait for diagnosis
  6. Read disease name from result card

LOCATORS: All "# UPDATE" values must be confirmed with Appium Inspector
while Plantix is running on an Android emulator or real device.
"""

import logging
import time

from appium.webdriver.common.appiumby import AppiumBy

from pages.base_page import BasePage, Locator

logger = logging.getLogger(__name__)


class PlantixHomePage(BasePage):
    # ── UPDATE ──────────────────────────────────────────────────────────────
    SCAN_FAB:   Locator = (AppiumBy.ACCESSIBILITY_ID, "Scan Plant")              # UPDATE
    CAMERA_BTN: Locator = (AppiumBy.ID, "com.peat.GrowBig:id/scan_button")       # UPDATE
    # ────────────────────────────────────────────────────────────────────────

    def tap_scan(self) -> "PlantixCropSelectPage":
        for locator in [self.SCAN_FAB, self.CAMERA_BTN]:
            if self.is_visible(locator, timeout=5):
                self.tap(locator)
                logger.info("Plantix: tapped scan button")
                return PlantixCropSelectPage(self.driver)
        # Fallback: look for any FAB
        fab = (AppiumBy.XPATH,
               '//android.widget.ImageButton | '
               '//android.widget.FloatingActionButton')
        self.tap(fab, timeout=10)
        return PlantixCropSelectPage(self.driver)


class PlantixCropSelectPage(BasePage):
    """
    Plantix requires the user to pick the crop before uploading a photo.
    We always select "Potato" for Deliverable 3.
    """
    # ── UPDATE ──────────────────────────────────────────────────────────────
    SEARCH_CROP: Locator = (AppiumBy.ID, "com.peat.GrowBig:id/search_field")     # UPDATE
    POTATO_ITEM: Locator = (AppiumBy.XPATH,
                             '//*[contains(@text,"Potato") '
                             'or contains(@content-desc,"Potato")]')              # UPDATE
    # ────────────────────────────────────────────────────────────────────────

    def select_potato(self) -> "PlantixDiagnosisPage":
        if self.is_visible(self.SEARCH_CROP, timeout=5):
            el = self.find(self.SEARCH_CROP)
            el.send_keys("Potato")
            time.sleep(0.5)
        self.tap(self.POTATO_ITEM, timeout=15)
        logger.info("Plantix: selected Potato crop")
        return PlantixDiagnosisPage(self.driver)


class PlantixDiagnosisPage(BasePage):
    # ── UPDATE ──────────────────────────────────────────────────────────────
    GALLERY_BTN:  Locator = (AppiumBy.ID, "com.peat.GrowBig:id/gallery_button")  # UPDATE
    TAKE_PHOTO:   Locator = (AppiumBy.ID, "com.peat.GrowBig:id/camera_button")   # UPDATE

    # Result locators
    DISEASE_NAME: Locator = (AppiumBy.ID, "com.peat.GrowBig:id/disease_name")    # UPDATE
    RESULT_CARD:  Locator = (AppiumBy.ID, "com.peat.GrowBig:id/result_card")     # UPDATE
    HEALTHY_TEXT: Locator = (AppiumBy.XPATH,
                              '//*[contains(@text,"Healthy") '
                              'or contains(@text,"No disease")]')                 # UPDATE
    BLURRY_MSG:   Locator = (AppiumBy.XPATH,
                              '//*[contains(@text,"blurry") '
                              'or contains(@text,"unclear")]')                    # UPDATE
    ERROR_MSG:    Locator = (AppiumBy.XPATH,
                              '//*[contains(@text,"failed") '
                              'or contains(@text,"error")]')                      # UPDATE
    # ────────────────────────────────────────────────────────────────────────

    def open_gallery(self) -> None:
        if self.is_visible(self.GALLERY_BTN, timeout=10):
            self.tap(self.GALLERY_BTN)
        else:
            gallery_xpath = (AppiumBy.XPATH,
                             '//*[contains(@text,"Gallery") '
                             'or contains(@text,"Library") '
                             'or contains(@content-desc,"Gallery")]')
            self.tap(gallery_xpath, timeout=10)
        time.sleep(1)

    def select_image(self, filename: str) -> None:
        self.open_gallery()
        self.select_photo_from_gallery_android(filename)
        time.sleep(1)

    def get_diagnosis(self, timeout: int = 60) -> str:
        """
        Read diagnosis from the Plantix result card.

        Returns: "disease", "healthy", "blurry_error", "detection_failed", "uncertain"
        """
        time.sleep(3)  # allow AI processing

        if self.is_visible(self.BLURRY_MSG, timeout=5):
            logger.info("Plantix: blurry image message shown")
            return "blurry_error"

        if self.is_visible(self.ERROR_MSG, timeout=3):
            logger.info("Plantix: detection failed message shown")
            return "detection_failed"

        if self.is_visible(self.DISEASE_NAME, timeout=timeout):
            raw = self.get_text(self.DISEASE_NAME).lower()
            logger.info("Plantix disease name: %s", raw)
            if "healthy" in raw or "no disease" in raw:
                return "healthy"
            return "disease"

        if self.is_visible(self.HEALTHY_TEXT, timeout=5):
            logger.info("Plantix: Healthy result")
            return "healthy"

        if self.is_visible(self.RESULT_CARD, timeout=timeout):
            raw = self.get_text(self.RESULT_CARD).lower()
            if "healthy" in raw:
                return "healthy"
            if raw:
                return "disease"

        logger.warning("Plantix: no recognisable result found")
        return "uncertain"

    def get_disease_label(self) -> str:
        """Return the exact disease label text shown on the result card."""
        if self.is_visible(self.DISEASE_NAME, timeout=10):
            return self.get_text(self.DISEASE_NAME)
        return ""

    def submit_image_and_get_diagnosis(self, filename: str) -> tuple[str, str]:
        """Select an image and return (diagnosis_type, label_text)."""
        self.select_image(filename)
        diagnosis = self.get_diagnosis()
        label = self.get_disease_label()
        return diagnosis, label
