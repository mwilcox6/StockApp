#!/bin/bash
# Start Stock App + ngrok in one command

echo "🚀 Starting Stock Analysis App with Remote Access..."
echo ""

# Kill any existing Streamlit processes on port 8501
pkill -f "streamlit run 0_Home.py" 2>/dev/null

cd /Users/morganw/StockApp/revamp_app

# Start Streamlit in background
echo "📊 Starting Streamlit app..."
nohup streamlit run 0_Home.py --server.port 8501 > /tmp/streamlit.log 2>&1 &

# Wait for app to start
echo "⏳ Waiting for app to start..."
sleep 5

# Check if app is running
if lsof -Pi :8501 -sTCP:LISTEN -t >/dev/null 2>&1 ; then
    echo "✅ App is running!"
    echo ""
    echo "🌐 Starting ngrok tunnel..."
    echo "📱 Copy the https URL to access from your iPad!"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    
    # Start ngrok (this will run in foreground)
    ngrok http 8501
else
    echo "❌ Failed to start app"
    echo "Check logs: tail -f /tmp/streamlit.log"
    exit 1
fi

