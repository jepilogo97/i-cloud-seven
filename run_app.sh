#!/bin/bash

echo "============================================================"
echo "Bank Term Deposit Prediction - Quick Start"
echo "============================================================"
echo ""

echo "[Step 1] Checking Python installation..."
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 not found! Please install Python 3.8+"
    exit 1
fi
python3 --version
echo "OK: Python found!"
echo ""

echo "[Step 2] Installing dependencies..."
pip3 install -r requirements.txt --quiet
if [ $? -ne 0 ]; then
    echo "ERROR: Failed to install dependencies"
    exit 1
fi
echo "OK: Dependencies installed!"
echo ""

echo "[Step 3] Training advanced model..."
echo "This may take 5-10 minutes..."
python3 src/advanced_modeling.py
if [ $? -ne 0 ]; then
    echo "ERROR: Model training failed"
    exit 1
fi
echo "OK: Model trained successfully!"
echo ""

echo "[Step 4] Launching web application..."
echo ""
echo "The app will open in your browser at http://localhost:8501"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""
python3 -m streamlit run src/app.py
