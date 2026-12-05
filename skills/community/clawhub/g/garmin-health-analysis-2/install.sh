#!/usr/bin/env bash
# Garmin Health Analysis - Clawdbot Skill Installation
# Run this after cloning the skill to your Clawdbot skills directory

set -e  # Exit on error

echo "🏃 Installing Garmin Health Analysis Skill..."
echo

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: Python 3 is required but not found"
    exit 1
fi

echo "✓ Python 3 found: $(python3 --version)"

# Install Python dependencies
echo
echo "📦 Installing Python dependencies..."

if pip3 install --user 'garminconnect>=0.3.18' curl_cffi fitparse gpxpy 2>/dev/null; then
    echo "✓ Dependencies installed (--user)"
elif pip3 install --break-system-packages 'garminconnect>=0.3.18' curl_cffi fitparse gpxpy 2>/dev/null; then
    echo "✓ Dependencies installed (--break-system-packages)"
elif pip3 install 'garminconnect>=0.3.18' curl_cffi fitparse gpxpy 2>/dev/null; then
    echo "✓ Dependencies installed (system-wide)"
else
    echo "❌ Failed to install Python dependencies"
    echo "   Try manually: pip3 install 'garminconnect>=0.3.18' curl_cffi fitparse gpxpy"
    exit 1
fi

# Credentials are NOT written into the skill directory. A config.json here is
# one `git add` away from publishing a password: that is exactly how the leak of
# 2026 happened, and the loader has since been removed so the file has no effect
# anyway. Point the user at the environment instead.

# Success
echo
echo "✅ Installation complete!"
echo
echo "Next steps:"
echo "  1. Add your Garmin credentials as environment variables:"
echo "     - GARMIN_EMAIL and GARMIN_PASSWORD in the environment, or"
echo "     - the OpenClaw skills config for this skill"
echo "     Do not create a config.json in this directory: it is not read."
echo
echo "  2. Authenticate:"
echo "     python3 scripts/garmin_auth.py login"
echo
echo "  3. Test:"
echo "     python3 scripts/garmin_data.py summary --days 7"
echo
echo "📖 Read SKILL.md for full documentation"
