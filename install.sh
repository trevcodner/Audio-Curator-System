#!/bin/bash

# --- Audio Curator Studio: Stellar Installer ---
# This script prepares your Mac for high-velocity audio production.

echo "🏟️  Igniting Studio Installation..."

# 1. Environment Check
if ! command -v python3 &> /dev/null; then
    echo "❌ ERROR: Python 3 not found. Please install Python from python.org."
    exit 1
fi

# 2. Virtual Environment Setup
echo "🛠️  Creating isolated Virtual Environment (.venv)..."
python3 -m venv .venv
source .venv/bin/activate

# 3. Dependency Flush
echo "📦  Installing Master Dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# 4. System Logic Check
echo "🔍  Checking System Dependencies..."
if command -v ffmpeg &> /dev/null; then
    echo "✅ FFmpeg: Operational"
else
    echo "⚠️  WARNING: FFmpeg not detected. Required for audio merging."
    echo "   (Recommendation: Install via brew: 'brew install ffmpeg')"
fi

if command -v ollama &> /dev/null; then
    echo "✅ Ollama: Operational"
else
    echo "⚠️  WARNING: Ollama not detected. Required for AI reasoning."
    echo "   (Recommendation: Download from ollama.com)"
fi

# 5. Data Readiness
echo "🧬  Synchronizing Database Schema..."
python3 database.py

echo ""
echo "✨  INSTALLATION COMPLETE: Your Studio is ready for production."
echo "🏟️  To launch: Double-click 'Studio.command' or run 'source .venv/bin/activate && python3 app.py'"
