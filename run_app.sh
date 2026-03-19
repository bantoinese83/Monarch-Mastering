#!/bin/bash
# Mastermind App Runner
# Antigravity 2026

echo "Starting Mastermind AI Mastering Engine..."
source venv/bin/activate
export PYTHONPATH=$PYTHONPATH:.
python3 -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
