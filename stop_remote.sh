#!/bin/bash
# Stop Stock App and ngrok

echo "🛑 Stopping Stock Analysis App..."

# Kill Streamlit
pkill -f "streamlit run 0_Home.py"

# Kill ngrok
pkill ngrok

echo "✅ All services stopped"

