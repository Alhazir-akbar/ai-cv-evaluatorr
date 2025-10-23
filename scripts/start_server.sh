#!/bin/bash

# Start CV Screening API Server

echo "================================================"
echo "🚀 Starting CV Screening API Server"
echo "================================================"

# Change to project directory
cd "$(dirname "$0")/.."

# Activate virtual environment
source venv/bin/activate

# Check if port 8000 is already in use
if lsof -Pi :8000 -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo ""
    echo "  Warning: Port 8000 is already in use"
    echo "Attempting to kill existing process..."
    lsof -ti:8000 | xargs kill -9 2>/dev/null
    sleep 2
fi

# Start the server
echo ""
echo "Starting FastAPI server..."
echo ""
echo "📍 API URL: http://localhost:8000"
echo "📍 Vector Evaluation: http://localhost:8000/vector"
echo "📍 API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Run uvicorn
./venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
