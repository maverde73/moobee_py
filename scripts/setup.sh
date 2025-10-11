#!/bin/bash

# Setup script for BE_py Python environment
# Date: 29 September 2025, 14:30

echo "🚀 Setting up Python environment for BE_py..."

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

echo "✅ Python version: $(python3 --version)"

# Remove old virtual environment if exists
if [ -d ".venv" ]; then
    echo "🗑️  Removing old virtual environment..."
    rm -rf .venv
fi

# Create new virtual environment
echo "📦 Creating virtual environment..."
python3 -m venv .venv

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source .venv/bin/activate

# Upgrade pip
echo "⬆️  Upgrading pip..."
python -m pip install --upgrade pip

# Install requirements
echo "📦 Installing requirements..."
pip install -r requirements.txt

# Create .env file if not exists
if [ ! -f ".env" ]; then
    echo "📝 Creating .env file..."
    cat > .env << EOL
# FastAPI Configuration
API_HOST=0.0.0.0
API_PORT=8001
API_RELOAD=True

# Security
NODEJS_API_TOKEN=secret-shared-token-moobee-2025
SECRET_KEY=your-secret-key-for-jwt-tokens

# Database (Read-Only for Python)
DATABASE_URL=postgresql://user:password@localhost:5432/moobee_db
DATABASE_READONLY=true

# OpenAI Configuration
OPENAI_API_KEY=your-openai-api-key
OPENAI_MODEL=gpt-4

# LangChain Configuration
LANGCHAIN_TRACING_V2=false
LANGCHAIN_API_KEY=

# Redis Cache (Optional)
REDIS_URL=redis://localhost:6379

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json

# CORS
CORS_ORIGINS=["http://localhost:3000", "http://localhost:5173"]
EOL
    echo "⚠️  Please update .env with your actual configuration!"
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "📌 Next steps:"
echo "1. Update .env file with your configuration"
echo "2. Activate the environment: source .venv/bin/activate"
echo "3. Run the server: python api/main.py"
echo ""
echo "🎯 Quick start:"
echo "   source .venv/bin/activate && python api/main.py"