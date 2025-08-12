#!/bin/bash

echo "🚀 Starting Timeline Extraction System"
echo "======================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed"
    exit 1
fi

# Check if Java is installed
if ! command -v java &> /dev/null; then
    echo "❌ Java is not installed"
    exit 1
fi

# Install dependencies
echo "📦 Installing dependencies..."
pip3 install -q Flask requests beautifulsoup4 lxml

# Check HeidelTime
if [ ! -f "/Users/darwinborges/deep-research-chat/heideltime-maven/heideltime/target/de.unihd.dbs.heideltime.standalone.jar" ]; then
    echo "⚠️  HeidelTime JAR not found. Please run setup first."
    exit 1
fi

echo "✅ All dependencies OK"
echo ""

# Set OpenAI API key if available
if [ -n "$OPENAI_API_KEY" ]; then
    echo "✅ OpenAI API key found - AI enhancement enabled"
else
    echo "ℹ️  No OpenAI API key - AI enhancement disabled"
    echo "   Set OPENAI_API_KEY environment variable to enable"
fi

echo ""
echo "🌐 Starting web server..."
echo "   Open: http://127.0.0.1:5000"
echo ""
echo "Press Ctrl+C to stop"
echo ""

# Start Flask app
python3 app.py