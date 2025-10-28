#!/bin/bash
# ngrok tunnel script for remote access

echo "🌐 Starting ngrok tunnel..."
echo "⚠️  Make sure your Streamlit app is running first!"
echo ""
echo "Checking if app is running on port 8501..."

# Check if port 8501 is in use
if lsof -Pi :8501 -sTCP:LISTEN -t >/dev/null ; then
    echo "✅ App is running on port 8501"
    echo ""
    echo "🚀 Starting ngrok..."
    echo "📱 You'll get a public URL to access from anywhere!"
    echo ""
    ngrok http 8501
else
    echo "❌ ERROR: No app running on port 8501"
    echo ""
    echo "Please start the app first:"
    echo "  ./start_app.sh"
    echo ""
    echo "Or in a separate terminal:"
    echo "  cd /Users/morganw/StockApp/revamp_app"
    echo "  streamlit run 0_Home.py"
    exit 1
fi

