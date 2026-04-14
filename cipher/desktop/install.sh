#!/bin/bash
# CIPHER Desktop Installer
# Linux & macOS setup script

set -e

echo "=========================================="
echo "CIPHER - Desktop Installer (Phase 1)"
echo "=========================================="
echo ""

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}' | cut -d'.' -f1,2)
MIN_VERSION="3.11"

if [[ $(echo -e "$PYTHON_VERSION\n$MIN_VERSION" | sort -V | head -n1) != $MIN_VERSION ]]; then
    echo "❌ Python 3.11+ required (found: $PYTHON_VERSION)"
    exit 1
fi

echo "✓ Python $PYTHON_VERSION detected"
echo ""

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    echo "✓ Virtual environment created"
else
    echo "✓ Virtual environment already exists"
fi

# Activate virtual environment
source venv/bin/activate
echo "✓ Virtual environment activated"
echo ""

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
echo "✓ Dependencies installed"
echo ""

# Setup configuration
if [ ! -f ".env" ]; then
    echo "Creating .env file..."
    cp .env.example .env
    echo "⚠️  Please edit .env and add your API keys:"
    echo "   - ANTHROPIC_API_KEY (get from https://console.anthropic.com)"
    echo ""
else
    echo "✓ .env file already exists"
fi

# Create data directories
mkdir -p data/chroma logs
echo "✓ Data and log directories created"
echo ""

echo "=========================================="
echo "✓ CIPHER installation complete!"
echo "=========================================="
echo ""
echo "To run CIPHER:"
echo "  1. Activate venv: source venv/bin/activate"
echo "  2. Start interactive mode: python3 cipher.py"
echo "  3. Or run a single command: python3 cipher.py --command 'your command'"
echo ""
