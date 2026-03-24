#!/bin/bash
# start.sh
# ============================================
# START EVERYTHING AT ONCE
# ============================================
#
# Usage:
#   chmod +x start.sh    (run this once to make it executable)
#   ./start.sh           (run this to start everything)
#
# This starts:
#   - Python API server (port 8000)
#   - Telegram bot
#   - WhatsApp bridge
#
# Press Ctrl+C to stop everything
# ============================================

echo "🤖 Starting Weekend Agent..."
echo ""

# Check venv is activated
if [ -z "$VIRTUAL_ENV" ]; then
    echo "⚠️  Virtual environment not activated!"
    echo "   Run: source venv/bin/activate"
    echo "   Then run ./start.sh again"
    exit 1
fi

# Check .env file exists
if [ ! -f ".env" ]; then
    echo "❌ .env file not found!"
    echo "   Copy .env and fill in your tokens"
    exit 1
fi

# Function to kill all background processes on Ctrl+C
cleanup() {
    echo ""
    echo "🛑 Stopping all services..."
    kill $(jobs -p) 2>/dev/null
    exit 0
}
trap cleanup INT

# Start Python API server in background
echo "1️⃣  Starting API server..."
python main.py &
API_PID=$!
sleep 2  # Wait for server to start

# Start Telegram bot in background
echo "2️⃣  Starting Telegram bot..."
python interfaces/telegram/bot.py &
TELEGRAM_PID=$!

# Start WhatsApp bridge
echo "3️⃣  Starting WhatsApp bridge..."
cd interfaces/whatsapp
node index.js &
WA_PID=$!
cd ../..

echo ""
echo "✅ All services started!"
echo ""
echo "   📡 API Server:    http://localhost:8000"
echo "   🤖 Telegram bot:  running"
echo "   📱 WhatsApp:      check terminal for QR code"
echo ""
echo "Press Ctrl+C to stop everything"
echo ""

# Wait for all background jobs
wait
