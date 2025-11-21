#!/bin/bash

# Start PaddleOCR Service with proper setup
# This script ensures the service starts cleanly with model warmup

set -e

echo "🐼 Starting PaddleOCR Service..."
echo ""

# Get script directory
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

# Check if venv exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found!"
    echo "   Run: npm run setup"
    exit 1
fi

# Kill any existing processes
echo "🧹 Cleaning up old processes..."
pkill -f "paddleocr.*server.py" || true
sleep 1

# Activate venv and start
echo "🚀 Starting service..."
echo ""
source venv/bin/activate
python src/server.py
