#!/bin/bash

echo "🛑 Stopping all running scrapers..."
pkill -f uvicorn
pkill -f streamlit

echo "📂 navigating to project folder..."
cd /opt/coc-scraper
source venv/bin/activate

echo "♻️ Restarting API Server (Idle Mode)..."
# Start with 16 workers, but no active tasks
nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 16 > output.log 2>&1 &

echo "✅ Scraper tasks stopped. Server is ready for new commands."
