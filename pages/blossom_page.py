"""
Blossom – Plant Care App (iOS) page object.

Flow:
  1. Launch app → Home screen
  2. Tap the "Diagnose" / camera scan button
  3. Tap "Choose from Library" → iOS photo picker opens
  4. Select 3 photos (multi-select or sequential)
  5. Tap "Done" / "Analyze"
  6. Wait for result screen
  7. Read diagnosis label (disease name or "Healthy")

LOCATORS: All values prefixed with "# UPDATE" must be verified with
Appium Inspector while the app is running on a real device or simulator.
"""

import logging
import time

from appium.webdriver.common.appiumby import AppiumBy

from pages.base_page import BasePage, Locator

logger = logging.getLogger(__name__)


class BlossomHomePage(BasePage):
    # ── UPDATE these after inspecting with Appium Inspector ────────────────
    DIAGNOSE_BTN: Locator = (AppiumBy.ACCESSIBILITY_ID, "Diagnose")        # UPDATE
    CAMERA_TAB:   Locator = (AppiumBy.ACCESSIBILITY_ID, "Camera")          # UPDATE
    SCAN_BTN:     Locator = (AppiumBy.XPATH,
                             '//XCUIElementTypeButton[@name="Scan"]')       # UPDATE

    def tap_diagnose(self) -> "BlossomDiagnosisPage":
        """Navigate to the diagnosis / photo selection screen."""
        for locator in [self.DIAGNOSE_BTN, self.CAMERA_TAB, self.SCAN_BTN]:
            if self.is_visible(locator, timeout=5):
                self.tap(locator)
                logger.info("Blossom: tapped diagnose button")
                return BlossomDiagnosisPage(self.driver)
        raise RuntimeError(
            "Could not find the Diagnose button on the Blossom home screen. "
            "Update DIAGNOSE_BTN locator in blossom_page.py."
        )


class BlossomDiagnosisPage(BasePage):
    # ── UPDATE ──────────────────────────────────────────────────────────────
    GALLERY_BTN:  Locator = (AppiumBy.ACCESSIBILITY_ID, "Choose from Library")  # UPDATE
    PHOTO_PICKER_DONE: Locator = (AppiumBy.XPATH,
                                   '//XCUIElementTypeButton[@name="Done"]')      # UPDATE
    ANALYZE_BTN:  Locator = (AppiumBy.ACCESSIBILITY_ID, "Analyze")              # UPDATE
    ADD_MORE_BTN: Locator = (AppiumBy.ACCESSIBILITY_ID, "Add Photo")            # UPDATE

    # Result screen locators
    RESULT_LABEL: Locator = (AppiumBy.XPATH,
                              '//XCUIElementTypeStaticText[contains(@name,"Bacterial") '
                              'or contains(@name,"Healthy") '
                              'or contains(@name,"Disease")]')                   # UPDATE
    HEALTHY_LABEL:  Locator = (AppiumBy.ACCESSIBILITY_ID, "Healthy")            # UPDATE
    DISEASE_LABEL:  Locator = (AppiumBy.ACCESSIBILITY_ID, "Bacterial Spot")     # UPDATE
    TREATMENT_SECTION: Locator = (AppiumBy.ACCESSIBILITY_ID, "Treatment")       # UPDATE

    # ────────────────────────────────────────────────────────────────────────

    def open_photo_library(self) -> None:
        """Tap 'Choose from Library' and dismiss any permission dialogs."""
        if self.is_visible(self.GALLERY_BTN, timeout=10):
            self.tap(self.GALLERY_BTN)
        else:
            # Some Blossom versions show a camera view by default; look for
            # a gallery/library icon instead.
            library_icon = (AppiumBy.XPATH,
                            '//XCUIElementTypeButton[contains(@name,"Library") '
                            'or contains(@name,"Photo")]')
            self.tap(library_icon, timeout=10)
        self.dismiss_permission_dialog_ios()
        time.sleep(1)

    def select_photos(self, filenames: list[str]) -> None:
        """
        Select `len(filenames)` photos from the iOS library picker.
        Images must have been injected into the simulator before calling this.
        Photos are expected to be the most recently added (injected last = index 0).
        """
        self.open_photo_library()
        # Blossom accepts up to 3 photos; select them in reverse injection order
        # so that the newest (index 0) = last injected file
        for i in range(len(filenames)):
            self.select_photo_from_gallery_ios(photo_index=i)
            time.sleep(0.4)
        # Confirm selection
        if self.is_visible(self.PHOTO_PICKER_DONE, timeout=5):
            self.tap(self.PHOTO_PICKER_DONE)
        time.sleep(1)

    def analyze(self) -> None:
        """Tap the Analyze / Submit button to trigger AI diagnosis."""
        for locator in [self.ANALYZE_BTN,
                        (AppiumBy.XPATH, '//XCUIElementTypeButton[@name="Analyze"]'),
                        (AppiumBy.XPATH, '//XCUIElementTypeButton[contains(@name,"Submit")]')]:
            if self.is_visible(locator, timeout=5):
                self.tap(locator)
                logger.info("Blossom: tapped Analyze")
                return
        raise RuntimeError(
            "Could not find the Analyze button. Update ANALYZE_BTN locator."
        )

    def get_diagnosis(self, timeout: int = 45) -> str:
        """
        Read and return the top-level diagnosis text from the result screen.
        Waits up to `timeout` seconds for the result to appear.

        Returns one of: "disease", "healthy", "uncertain"
        """
        # Wait for result screen to load
        time.sleep(2)

        # Try specific labels first
        if self.is_visible(self.DISEASE_LABEL, timeout=timeout):
            label = self.get_text(self.DISEASE_LABEL)
            logger.info("Blossom diagnosis: %s", label)
            return "disease"

        if self.is_visible(self.HEALTHY_LABEL, timeout=5):
            logger.info("Blossom diagnosis: Healthy")
            return "healthy"

        # Generic result label fallback
        if self.is_visible(self.RESULT_LABEL, timeout=5):
            raw = self.get_text(self.RESULT_LABEL).lower()
            logger.info("Blossom raw result text: %s", raw)
            if any(kw in raw for kw in ("bacterial", "spot", "disease", "blight", "infection")):
                return "disease"
            if "healthy" in raw:
                return "healthy"

        logger.warning("Blossom: no recognisable diagnosis found on result screen")
        return "uncertain"

    def has_treatment_guidance(self) -> bool:
        """Return True if a treatment/management section is visible."""
        return self.is_visible(self.TREATMENT_SECTION, timeout=5)

    # ── High-level convenience method used by tests ──────────────────────────

    def submit_photos_and_get_diagnosis(self, filenames: list[str]) -> str:
        """
        Full flow: select photos → analyze → return diagnosis string.
        """
        self.select_photos(filenames)
        self.analyze()
        return self.get_diagnosis()
