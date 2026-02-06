#!/bin/bash

# Define the "Kill Switch" file location
STOP_FILE="/opt/coc-scraper/stop.txt"

# ==========================================
# PART 1: SYSTEM RESET & STARTUP
# ==========================================
echo "🛑 Killing old processes..."
pkill -f uvicorn
pkill -f streamlit

echo "♻️ Restarting Services..."
sudo systemctl restart postgresql
sudo systemctl restart redis-server

echo "🚀 Tuning System Limits..."
ulimit -n 100000

echo "📂 Activating Environment..."
cd /opt/coc-scraper
source venv/bin/activate

# Remove any old stop file so it doesn't stop immediately
if [ -f "$STOP_FILE" ]; then
    echo "🧹 Removing old stop file..."
    rm "$STOP_FILE"
fi

echo "🔥 Starting API Server (16 Workers)..."
nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 16 > output.log 2>&1 &

echo "📊 Starting Dashboard..."
nohup streamlit run app/dashboard.py --server.port 8501 --server.address 0.0.0.0 > streamlit.log 2>&1 &

echo "✅ System Online. Dashboard: http://45.63.88.97:8501"
echo "⏳ Waiting 15s for API to fully boot..."
sleep 15

# ==========================================
# PART 2: THE INFINITE WORK LOOP (With Breaker)
# ==========================================
while true; do 
    # BREAKER CHECK 1
    if [ -f "$STOP_FILE" ]; then
        echo "🛑 Stop command detected! Exiting loop..."
        rm "$STOP_FILE"
        break
    fi

    echo "----------------------------------------"
    echo "🚀 Phase 1: Triggering Grid Discovery..."
    curl -X POST http://localhost:8000/trigger/grid_discovery
    echo ""
    echo "⏳ Sleeping 20s..."
    sleep 20
    
    # BREAKER CHECK 2
    if [ -f "$STOP_FILE" ]; then
        echo "🛑 Stop command detected! Exiting loop..."
        rm "$STOP_FILE"
        break
    fi
    
    echo "💎 Phase 2: Triggering Enrichment (TH Data)..."
    curl -X POST http://localhost:8000/trigger/enrich
    echo ""
    echo "⏳ Sleeping 20s..."
    sleep 20
    
    # BREAKER CHECK 3
    if [ -f "$STOP_FILE" ]; then
        echo "🛑 Stop command detected! Exiting loop..."
        rm "$STOP_FILE"
        break
    fi
    
    echo "🏆 Phase 3: Triggering CWL Fetch..."
    curl -X POST http://localhost:8000/trigger/smart_cwl
    echo ""
    echo "⏳ Cycle complete. Restarting loop in 20s..."
    sleep 20
done

echo "👋 Loop terminated successfully."
