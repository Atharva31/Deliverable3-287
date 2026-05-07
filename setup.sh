#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# CMPE 287 – Deliverable 3 – Appium Test Automation Setup
# Run once to prepare the environment:   bash setup.sh
# ─────────────────────────────────────────────────────────────────────────────
set -euo pipefail

PYTHON=/opt/homebrew/bin/python3.11
VENV=venv

echo "======================================================"
echo "  CMPE 287 – Appium Test Framework Setup"
echo "======================================================"

# 1. Create virtualenv if it doesn't exist
if [ ! -d "$VENV" ]; then
    echo "[1/5] Creating Python 3.11 virtual environment..."
    $PYTHON -m venv $VENV
else
    echo "[1/5] Virtual environment already exists – skipping."
fi

# 2. Install Python dependencies
echo "[2/5] Installing Python dependencies..."
$VENV/bin/pip install --upgrade pip -q
$VENV/bin/pip install -r requirements.txt -q
echo "       Done."

# 3. Copy .env if not present
if [ ! -f ".env" ]; then
    echo "[3/5] Creating .env from template..."
    cp .env.example .env
    echo "       ⚠  Edit .env and set your bundle IDs / UDIDs before running tests."
else
    echo "[3/5] .env already exists – skipping."
fi

# 4. Create reports directory
mkdir -p reports
echo "[4/5] Reports directory ready."

# 5. Verify local Appium is installed
echo "[5/5] Checking local Appium installation..."
if [ -f "node_modules/.bin/appium" ]; then
    APPIUM_VER=$(node_modules/.bin/appium --version 2>/dev/null || echo "unknown")
    echo "       Appium version: $APPIUM_VER (local)"
else
    echo "       Installing Appium locally..."
    npm install appium
    node_modules/.bin/appium driver install uiautomator2
fi

echo ""
echo "======================================================"
echo "  Setup complete!"
echo ""
echo "  Next steps:"
echo "  1. Edit .env – set bundle IDs and device info"
echo "  2. Add test images to test_data/images/<app>/"
echo "     (see each app folder's README.md for filenames)"
echo "  3. Start Appium:   appium --port 4723"
echo "  4. Boot simulator: open -a Simulator"
echo "  5. Run tests:"
echo "     source venv/bin/activate"
echo "     pytest -v                           # all tests"
echo "     pytest -m smoke -v                  # smoke only"
echo "     pytest tests/test_blossom.py -v     # one app"
echo "======================================================"
