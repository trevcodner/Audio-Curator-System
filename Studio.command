#!/bin/bash

# --- Audio Curator Studio: Master Launcher ---
# Double-click this file to ignite the production environment.

# Get the directory where this script is located
CDIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
cd "$CDIR"

echo "🏟️  Igniting Audio Curator Studio..."

# 1. Activate Environment
if [ -d ".venv" ]; then
    source .venv/bin/activate
else
    echo "⚠️  Virtual environment not found. Running installer..."
    bash install.sh
    source .venv/bin/activate
fi

# 2. Launch Browser in background (wait a moment for server to start)
(sleep 3 && open "http://localhost:5001") &

# 3. Start Production Server
echo "🚀 Studio engine is operational at http://localhost:5001"
echo "🚦 (To stop the studio, close this window or press Ctrl+C)"
echo ""
python3 app.py
