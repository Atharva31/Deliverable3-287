"""
Appium WebDriver factory — creates and tears down driver sessions.
"""

import logging
from appium import webdriver
from config.capabilities import (
    APPIUM_SERVER_URL,
    blossom_options,
    agrio_options,
    plantid_options,
    plantix_options,
)

logger = logging.getLogger(__name__)

_OPTION_MAP = {
    "blossom": blossom_options,
    "agrio":   agrio_options,
    "plantid": plantid_options,
    "plantix": plantix_options,
}


def create_driver(app_name: str) -> webdriver.Remote:
    """
    Create and return an Appium RemoteWebDriver for the specified app.

    Args:
        app_name: One of "blossom", "agrio", "plantid", "plantix"

    Returns:
        Appium RemoteWebDriver instance

    Raises:
        ValueError: if app_name is not recognised
        Exception: if Appium server is unreachable or session creation fails
    """
    key = app_name.lower()
    if key not in _OPTION_MAP:
        raise ValueError(
            f"Unknown app '{app_name}'. Valid options: {list(_OPTION_MAP)}"
        )

    options = _OPTION_MAP[key]()
    logger.info("Creating Appium session for '%s' at %s", app_name, APPIUM_SERVER_URL)

    driver = webdriver.Remote(APPIUM_SERVER_URL, options=options)
    driver.implicitly_wait(10)
    logger.info("Session created: %s", driver.session_id)
    return driver


def quit_driver(driver: webdriver.Remote) -> None:
    """Safely quit the Appium driver session."""
    if driver:
        try:
            logger.info("Quitting Appium session: %s", driver.session_id)
            driver.quit()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Error while quitting driver: %s", exc)
