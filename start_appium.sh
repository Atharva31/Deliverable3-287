#!/usr/bin/env bash
# Start the local Appium server on port 4723 with Android SDK in scope
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

export ANDROID_HOME="$HOME/Library/Android/sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"

echo "ANDROID_HOME=$ANDROID_HOME"
echo "Starting local Appium server on port 4723..."
node_modules/.bin/appium --port 4723 --log-level info --allow-insecure uiautomator2:adb_shell
