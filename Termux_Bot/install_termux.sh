#!/data/data/com.termux/files/usr/bin/bash
# StickPick Bot — Termux installer
# Usage: bash install_termux.sh

set -e
echo "🚩 StickPick Bot — Termux Setup shuru..."

echo "📦 Python + FFmpeg install ho raha hai..."
pkg update -y
pkg install -y python ffmpeg

echo "🐍 Python packages install ho rahe hain..."
pip install --upgrade pip
pip install -r requirements.txt

echo ""
echo "✅ Setup complete!"
echo "Ab bot.py mein API_ID, API_HASH, BOT_TOKEN bharo, phir:"
echo "  python bot.py"
