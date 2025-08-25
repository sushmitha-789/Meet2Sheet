#!/bin/bash

# Meet2Sheet Setup Script
echo "🚀 Setting up Meet2Sheet project..."

# Check if we're in the right directory
if [ ! -f "README.md" ]; then
    echo "❌ Please run this script from the meet2sheet-complete directory"
    exit 1
fi

# Setup Flask API
echo "📦 Setting up Flask API..."
cd flask-api

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment and install dependencies
echo "Installing Python dependencies..."
source venv/bin/activate
pip install -r requirements.txt

# Create .env if it doesn't exist
if [ ! -f ".env" ]; then
    echo "Creating Flask API .env file..."
    cp .env.example .env
    echo "⚠️  Please edit flask-api/.env and add your GROQ_API_KEY"
fi

cd ..

# Setup Orchestrator
echo "📦 Setting up Node.js Orchestrator..."
cd orchestrator

# Install Node.js dependencies
echo "Installing Node.js dependencies..."
npm install

# Create .env if it doesn't exist
if [ ! -f ".env" ]; then
    echo "Creating Orchestrator .env file..."
    cp .env.example .env
    echo "⚠️  Please edit orchestrator/.env and add your Zoho credentials"
fi

cd ..

echo ""
echo "✅ Setup complete!"
echo ""
echo "📝 Next steps:"
echo "1. Edit flask-api/.env and add your GROQ_API_KEY"
echo "2. Edit orchestrator/.env and add your Zoho credentials"
echo "3. Run: cd flask-api && source venv/bin/activate && python app.py"
echo "4. Test with: cd orchestrator && node orchestrator.js /path/to/transcript.vtt"
echo ""
echo "🌐 Flask API will run on: http://localhost:5000"
echo "📖 See README.md for detailed usage instructions"
