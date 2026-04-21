#!/bin/bash
# Audio Curator "Flight Simulator" Master Control

echo "🏟️ Starting Audio Curator Flight Simulation..."

# Ensure we are in the right directory
cd "$(dirname "$0")"

# Optional: Ensure dependencies are met
# pip install -r requirements.txt --quiet

# Run the tests
echo "🧪 Running Automated Battle Drills..."
export PYTHONPATH=$PYTHONPATH:.
python3 -m pytest tests/ -v

# Check result
if [ $? -eq 0 ]; then
    echo "✅ FLIGHT SIMULATION SUCCESSFUL: All systems within nominal parameters."
else
    echo "❌ FLIGHT SIMULATION FAILED: Integrity Breach Detected. Check logs above."
    exit 1
fi
