#!/bin/bash
# Startup script for Stock Analysis App with ngrok support

echo "🚀 Starting Stock Analysis App..."
echo "📊 App will be available at: http://localhost:8501"
echo ""
echo "💡 For remote access (iPad, phone, etc.):"
echo "   Open a new terminal and run:"
echo "   cd /Users/morganw/StockApp/revamp_app"
echo "   ./start_ngrok.sh"
echo ""

cd /Users/morganw/StockApp/revamp_app
streamlit run 0_Home.py --server.port 8501

