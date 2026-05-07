"""
Appium desired capabilities for all four test applications.

HOW TO FIND BUNDLE IDs:
  iOS:     ideviceinstaller -l  (real device)
           xcrun simctl list apps  (simulator)
  Android: adb shell pm list packages | grep plantix

HOW TO FIND LOCATORS:
  Use Appium Inspector (https://github.com/appium/appium-inspector)
  Connect device → Start Session → Inspect UI tree → Copy locator values
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from appium.options.ios.xcuitest.base import XCUITestOptions
from appium.options.android.uiautomator2.base import UiAutomator2Options

load_dotenv(Path(__file__).parent.parent / ".env")

APPIUM_SERVER_URL = os.getenv("APPIUM_SERVER_URL", "http://127.0.0.1:4723")

# ─────────────────────────────────────────────────────────────────────────────
# iOS Device / Simulator shared settings
# ─────────────────────────────────────────────────────────────────────────────
IOS_DEVICE_NAME    = os.getenv("IOS_DEVICE_NAME", "iPhone 14")
IOS_PLATFORM_VER   = os.getenv("IOS_PLATFORM_VERSION", "16.4")
IOS_UDID           = os.getenv("IOS_UDID", "")          # empty = use simulator

# ─────────────────────────────────────────────────────────────────────────────
# Android Device / Emulator shared settings
# ─────────────────────────────────────────────────────────────────────────────
ANDROID_DEVICE_NAME   = os.getenv("ANDROID_DEVICE_NAME", "emulator-5554")
ANDROID_PLATFORM_VER  = os.getenv("ANDROID_PLATFORM_VERSION", "12.0")


def _base_ios_options() -> XCUITestOptions:
    opts = XCUITestOptions()
    opts.device_name       = IOS_DEVICE_NAME
    opts.platform_version  = IOS_PLATFORM_VER
    opts.no_reset          = True      # keep app state between runs
    opts.new_command_timeout = 120
    if IOS_UDID:
        opts.udid = IOS_UDID
    return opts


# ─────────────────────────────────────────────────────────────────────────────
# Blossom – Plant Care App  (iOS)
# ─────────────────────────────────────────────────────────────────────────────
def blossom_options() -> XCUITestOptions:
    opts = _base_ios_options()
    # UPDATE: replace with real bundle ID found via Appium Inspector or xcrun
    opts.bundle_id = os.getenv("BLOSSOM_BUNDLE_ID", "com.blossom.plantcare")
    return opts


# ─────────────────────────────────────────────────────────────────────────────
# Agrio – Crop Disease Scanner  (iOS)
# ─────────────────────────────────────────────────────────────────────────────
def agrio_options() -> XCUITestOptions:
    opts = _base_ios_options()
    # UPDATE: replace with real bundle ID
    opts.bundle_id = os.getenv("AGRIO_BUNDLE_ID", "com.agrio.cropdisease")
    return opts


# ─────────────────────────────────────────────────────────────────────────────
# Plant.Id – Plant Identifier & Care  (iOS)
# ─────────────────────────────────────────────────────────────────────────────
def plantid_options() -> XCUITestOptions:
    opts = _base_ios_options()
    # UPDATE: replace with real bundle ID
    opts.bundle_id = os.getenv("PLANTID_BUNDLE_ID", "com.plant.identifier")
    return opts


# ─────────────────────────────────────────────────────────────────────────────
# Plantix – Plant Disease Detection  (Android)
# ─────────────────────────────────────────────────────────────────────────────
def plantix_options() -> UiAutomator2Options:
    opts = UiAutomator2Options()
    opts.platform_version    = ANDROID_PLATFORM_VER
    opts.device_name         = ANDROID_DEVICE_NAME
    opts.no_reset            = True
    opts.new_command_timeout = 120
    # UPDATE: replace with real package name and launch activity
    opts.app_package  = os.getenv("PLANTIX_PACKAGE",  "com.peat.GartenBank")
    opts.app_activity = os.getenv("PLANTIX_ACTIVITY", "com.rob.plantix.base.activities.LaunchActivity")
    opts.uiautomator2_server_launch_timeout = 60000   # ms — default 30s is too tight
    return opts
