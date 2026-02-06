#!/bin/bash

echo "🛑 Cleaning up old processes..."
# Kill any existing scraper or dashboard to free up ports
pkill -f uvicorn
pkill -f streamlit

echo "♻️ Ensuring Database & Redis are running..."
# Start System Services (Database)
sudo systemctl restart postgresql
sudo systemctl restart redis-server

echo "🚀 Tuning Network Limits (For 192 vCPUs)..."
ulimit -n 100000

echo "📂 Activating Project Environment..."
cd /opt/coc-scraper
source venv/bin/activate

echo "🔥 Starting API Scraper (Background)..."
# 'nohup' keeps it alive. '&' puts it in background.
nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 16 > api.log 2>&1 &

echo "📊 Starting Dashboard UI (Background)..."
nohup streamlit run app/dashboard.py --server.port 8501 --server.address 0.0.0.0 > dashboard.log 2>&1 &

echo "✅ SUCCESS! Everything is running in the background."
echo "---------------------------------------------------"
echo "🌐 Dashboard: http://45.63.88.97:8501"
echo "📝 API Logs:  tail -f api.log"
echo "📝 UI Logs:   tail -f dashboard.log"
echo "---------------------------------------------------"
