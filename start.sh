#!/bin/bash
# SillyTavern Character Tool

echo "============================================================"
echo "   SillyTavern Character Tool"
echo "============================================================"
echo ""

# Setup virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

source venv/bin/activate
pip install -q -r requirements.txt

# Create session directory
mkdir -p flask_session

echo "Server starting..."
echo "Open browser: http://localhost:5000"
echo "Press Ctrl+C to stop"
echo "============================================================"
echo ""

python app.py
