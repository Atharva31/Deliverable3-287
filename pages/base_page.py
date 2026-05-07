"""
BasePage – shared Appium interaction primitives used by all app page objects.
"""

import logging
import time
from typing import Any

from appium.webdriver import Remote as AppiumDriver
from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import (
    NoSuchElementException,
    TimeoutException,
)
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

logger = logging.getLogger(__name__)

Locator = tuple[str, str]   # e.g. (AppiumBy.ACCESSIBILITY_ID, "Scan")


class BasePage:
    """Abstract base providing common find / tap / text helpers."""

    DEFAULT_TIMEOUT = 30   # seconds

    def __init__(self, driver: AppiumDriver) -> None:
        self.driver = driver

    # ── finding ──────────────────────────────────────────────────────────────

    def find(self, locator: Locator, timeout: int = DEFAULT_TIMEOUT) -> Any:
        """Wait for an element and return it."""
        try:
            return WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located(locator)
            )
        except TimeoutException:
            raise TimeoutException(
                f"Element not found within {timeout}s: {locator}"
            )

    def find_all(self, locator: Locator, timeout: int = DEFAULT_TIMEOUT) -> list:
        WebDriverWait(self.driver, timeout).until(
            EC.presence_of_element_located(locator)
        )
        return self.driver.find_elements(*locator)

    def is_visible(self, locator: Locator, timeout: int = 5) -> bool:
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.visibility_of_element_located(locator)
            )
            return True
        except TimeoutException:
            return False

    # ── interaction ──────────────────────────────────────────────────────────

    def tap(self, locator: Locator, timeout: int = DEFAULT_TIMEOUT) -> None:
        el = self.find(locator, timeout)
        el.click()
        logger.debug("Tapped: %s", locator)

    def get_text(self, locator: Locator, timeout: int = DEFAULT_TIMEOUT) -> str:
        el = self.find(locator, timeout)
        return (el.text or el.get_attribute("label") or "").strip()

    def swipe_up(self, distance: int = 300) -> None:
        size = self.driver.get_window_size()
        cx = size["width"] // 2
        start_y = size["height"] * 3 // 4
        end_y = start_y - distance
        self.driver.swipe(cx, start_y, cx, end_y, 500)

    def wait_for_activity_ios(self, timeout: int = 10) -> None:
        """Brief wait for iOS animation/transition to settle."""
        time.sleep(timeout * 0.1)   # 10 % of timeout as a short settle delay

    # ── iOS photo picker helpers ─────────────────────────────────────────────

    def dismiss_permission_dialog_ios(self) -> None:
        """Tap 'Allow' or 'OK' on camera/gallery permission dialogs."""
        allow_locators = [
            (AppiumBy.XPATH, '//XCUIElementTypeButton[@name="Allow"]'),
            (AppiumBy.XPATH, '//XCUIElementTypeButton[@name="Allow All Photos"]'),
            (AppiumBy.XPATH, '//XCUIElementTypeButton[@name="OK"]'),
        ]
        for loc in allow_locators:
            if self.is_visible(loc, timeout=3):
                self.tap(loc, timeout=3)
                logger.debug("Dismissed permission dialog via %s", loc)
                return

    def select_photo_from_gallery_ios(self, photo_index: int = 0) -> None:
        """
        Select the nth photo from the iOS photo picker (0-indexed, most
        recent first). Call once per photo when multi-select is not available.
        """
        # "Recents" album cell
        recents = (AppiumBy.XPATH, '//XCUIElementTypeCell[contains(@name,"Recents")]')
        if self.is_visible(recents, timeout=5):
            self.tap(recents, timeout=5)

        # Grid of photo thumbnails
        photos = self.find_all(
            (AppiumBy.XPATH, '//XCUIElementTypeImage'),
            timeout=15,
        )
        if not photos:
            raise NoSuchElementException("No photos found in gallery picker.")
        target = photos[min(photo_index, len(photos) - 1)]
        target.click()
        logger.debug("Selected photo at index %d from gallery", photo_index)

    def select_multiple_photos_ios(self, count: int) -> None:
        """
        Attempt long-press + multi-select for `count` recent photos.
        Falls back to tapping individually if multi-select is unavailable.
        """
        for i in range(count):
            self.select_photo_from_gallery_ios(photo_index=i)
            time.sleep(0.3)

    # ── Android gallery helpers ───────────────────────────────────────────────

    def select_photo_from_gallery_android(self, filename: str) -> None:
        """
        Navigate the Android file picker to our injected test image folder
        and select the file by name.
        """
        # Try tapping "Browse" if present
        browse_btn = (AppiumBy.XPATH, '//android.widget.Button[@text="Browse"]')
        if self.is_visible(browse_btn, timeout=5):
            self.tap(browse_btn, timeout=5)

        # Navigate to Pictures/qa_test_images via the file picker drawer
        pictures = (AppiumBy.XPATH, '//*[@text="Pictures"]')
        if self.is_visible(pictures, timeout=5):
            self.tap(pictures, timeout=5)

        qa_folder = (AppiumBy.XPATH, '//*[@text="qa_test_images"]')
        if self.is_visible(qa_folder, timeout=5):
            self.tap(qa_folder, timeout=5)

        # Select the specific file
        file_el = (AppiumBy.XPATH, f'//*[contains(@text,"{filename}")]')
        self.tap(file_el, timeout=15)
        logger.debug("Selected Android file: %s", filename)
