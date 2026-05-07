"""
Utilities for injecting test images into iOS Simulators and Android emulators
before each test case runs.

iOS Simulator  – uses `xcrun simctl addmedia <UDID> <path>`
Android        – uses `adb push <path> /sdcard/Pictures/` then media-scan
"""

import logging
import os
import subprocess
import time
from pathlib import Path

from dotenv import load_dotenv
from appium.webdriver import Remote as AppiumDriver

# Load project .env so ANDROID_HOME is available without touching the shell PATH
load_dotenv(Path(__file__).parent.parent / ".env")

logger = logging.getLogger(__name__)

# Absolute path to test_data/images/
IMAGES_ROOT = Path(__file__).parent.parent / "test_data" / "images"

# Resolve adb from ANDROID_HOME — never relies on system PATH
_ANDROID_HOME = Path(os.environ.get("ANDROID_HOME", "~/Library/Android/sdk")).expanduser()
ADB = str(_ANDROID_HOME / "platform-tools" / "adb")


def _image_path(app_name: str, filename: str) -> Path:
    """Return the absolute path for a test image belonging to an app."""
    return IMAGES_ROOT / app_name.lower() / filename


def verify_images_exist(app_name: str, filenames: list[str]) -> list[str]:
    """
    Check that every required image file exists on disk.
    Returns a list of missing filenames (empty list = all present).
    """
    missing = []
    for fname in filenames:
        p = _image_path(app_name, fname)
        if not p.exists():
            missing.append(str(p))
    return missing


# ─────────────────────────────────────────────────────────────────────────────
# iOS Simulator helpers
# ─────────────────────────────────────────────────────────────────────────────

def _get_booted_simulator_udid() -> str:
    """Return the UDID of the currently booted iOS simulator (first match)."""
    result = subprocess.run(
        ["xcrun", "simctl", "list", "devices", "booted", "--json"],
        capture_output=True, text=True, check=True,
    )
    import json
    data = json.loads(result.stdout)
    for runtime_devices in data.get("devices", {}).values():
        for device in runtime_devices:
            if device.get("state") == "Booted":
                return device["udid"]
    raise RuntimeError("No booted iOS simulator found. Boot a simulator first.")


def inject_image_ios_simulator(image_path: Path) -> None:
    """Add a single image to the iOS Simulator's Photos library."""
    if not image_path.exists():
        raise FileNotFoundError(f"Test image not found: {image_path}")
    udid = _get_booted_simulator_udid()
    subprocess.run(
        ["xcrun", "simctl", "addmedia", udid, str(image_path)],
        check=True,
    )
    logger.debug("Injected %s into simulator %s", image_path.name, udid)
    time.sleep(0.5)  # allow Photos to index the new asset


def inject_images_ios(app_name: str, filenames: list[str]) -> None:
    """Inject all images for a test case into the iOS Simulator Photos library."""
    for fname in filenames:
        path = _image_path(app_name, fname)
        inject_image_ios_simulator(path)


# ─────────────────────────────────────────────────────────────────────────────
# Android emulator helpers
# ─────────────────────────────────────────────────────────────────────────────

ANDROID_DEST_DIR = "/sdcard/Pictures/qa_test_images"


def inject_images_android(driver: AppiumDriver, app_name: str, filenames: list[str]) -> None:
    """
    Push images directly via adb push (no Appium shell needed) then trigger
    a media-store scan so the files appear in the Gallery picker.
    """
    subprocess.run([ADB, "shell", "mkdir", "-p", ANDROID_DEST_DIR], check=True)

    for fname in filenames:
        path = _image_path(app_name, fname)
        if not path.exists():
            raise FileNotFoundError(f"Test image not found: {path}")
        dest = f"{ANDROID_DEST_DIR}/{fname}"
        subprocess.run([ADB, "push", str(path), dest], check=True)
        logger.debug("adb push %s → %s", fname, dest)

    # Trigger media scanner so files appear in Gallery
    subprocess.run(
        [ADB, "shell", "am", "broadcast",
         "-a", "android.intent.action.MEDIA_SCANNER_SCAN_FILE",
         "-d", f"file://{ANDROID_DEST_DIR}"],
        check=True,
    )
    time.sleep(1)


# ─────────────────────────────────────────────────────────────────────────────
# Unified entry point used by test fixtures
# ─────────────────────────────────────────────────────────────────────────────

def inject_test_images(
    driver: AppiumDriver,
    app_name: str,
    filenames: list[str],
    platform: str,
) -> None:
    """
    Inject test images into the device/emulator based on platform.

    Args:
        driver:    Active Appium driver session
        app_name:  "blossom" | "agrio" | "plantid" | "plantix"
        filenames: List of image filenames (relative to test_data/images/<app>/)
        platform:  "iOS" | "Android"
    """
    missing = verify_images_exist(app_name, filenames)
    if missing:
        raise FileNotFoundError(
            f"Missing test images — place them in test_data/images/{app_name}/:\n"
            + "\n".join(f"  • {m}" for m in missing)
        )

    if platform.lower() == "ios":
        inject_images_ios(app_name, filenames)
    else:
        inject_images_android(driver, app_name, filenames)
