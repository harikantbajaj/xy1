#!/bin/bash

# AI Trading Signal Generator - Setup Script
# This script automates the setup process for local development

set -e  # Exit on error

echo "=========================================="
echo "  AI Trading Signal Generator - Setup    "
echo "=========================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running as root
if [ "$EUID" -eq 0 ]; then 
   echo -e "${RED}Please do not run as root${NC}"
   exit 1
fi

# Function to print colored messages
print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_info() {
    echo -e "${YELLOW}➜ $1${NC}"
}

# Check Python version
print_info "Checking Python version..."
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
    PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d'.' -f1)
    PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d'.' -f2)
    
    if [ "$PYTHON_MAJOR" -ge 3 ] && [ "$PYTHON_MINOR" -ge 8 ]; then
        print_success "Python $PYTHON_VERSION found"
    else
        print_error "Python 3.8+ is required. Current version: $PYTHON_VERSION"
        exit 1
    fi
else
    print_error "Python 3 is not installed"
    exit 1
fi

# Detect OS
print_info "Detecting operating system..."
OS="unknown"
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    OS="linux"
    print_success "Linux detected"
elif [[ "$OSTYPE" == "darwin"* ]]; then
    OS="macos"
    print_success "macOS detected"
elif [[ "$OSTYPE" == "msys" || "$OSTYPE" == "cygwin" ]]; then
    OS="windows"
    print_success "Windows detected"
else
    print_error "Unsupported operating system: $OSTYPE"
    exit 1
fi

# Install TA-Lib
print_info "Checking TA-Lib installation..."
if python3 -c "import talib" 2>/dev/null; then
    print_success "TA-Lib already installed"
else
    print_info "TA-Lib not found. Installing..."
    
    if [ "$OS" == "macos" ]; then
        if command -v brew &> /dev/null; then
            brew install ta-lib
            print_success "TA-Lib installed via Homebrew"
        else
            print_error "Homebrew not found. Please install Homebrew first: https://brew.sh"
            exit 1
        fi
        
    elif [ "$OS" == "linux" ]; then
        print_info "Installing TA-Lib from source..."
        wget http://prdownloads.sourceforge.net/ta-lib/ta-lib-0.4.0-src.tar.gz
        tar -xzf ta-lib-0.4.0-src.tar.gz
        cd ta-lib/
        ./configure --prefix=/usr
        make
        sudo make install
        cd ..
        rm -rf ta-lib ta-lib-0.4.0-src.tar.gz
        print_success "TA-Lib installed from source"
        
    else
        print_error "Please install TA-Lib manually for Windows"
        echo "Download from: https://www.lfd.uci.edu/~gohlke/pythonlibs/#ta-lib"
        exit 1
    fi
fi

# Create virtual environment
print_info "Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    print_success "Virtual environment created"
else
    print_success "Virtual environment already exists"
fi

# Activate virtual environment
print_info "Activating virtual environment..."
if [ "$OS" == "windows" ]; then
    source venv/Scripts/activate
else
    source venv/bin/activate
fi
print_success "Virtual environment activated"

# Upgrade pip
print_info "Upgrading pip..."
pip install --upgrade pip setuptools wheel
print_success "pip upgraded"

# Install Python dependencies
print_info "Installing Python dependencies..."
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt
    print_success "Python dependencies installed"
else
    print_error "requirements.txt not found"
    exit 1
fi

# Create necessary directories
print_info "Creating project directories..."
mkdir -p logs
mkdir -p mlruns
mkdir -p app/api
mkdir -p app/core
mkdir -p app/dashboard
mkdir -p app/utils
mkdir -p workflows
mkdir -p tests
print_success "Directories created"

# Create __init__.py files
print_info "Creating __init__.py files..."
touch app/__init__.py
touch app/api/__init__.py
touch app/core/__init__.py
touch app/dashboard/__init__.py
touch app/utils/__init__.py
touch workflows/__init__.py
touch tests/__init__.py
print_success "__init__.py files created"

# Setup environment file
print_info "Setting up environment file..."
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        cp .env.example .env
        print_success ".env file created from template"
        echo ""
        print_info "⚠️  IMPORTANT: Please edit .env file and add your API keys!"
        echo ""
    else
        print_error ".env.example not found"
    fi
else
    print_success ".env file already exists"
fi

# Create .gitignore
print_info "Creating .gitignore..."
cat > .gitignore << 'EOF'
# Environment
.env
venv/
env/

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Logs
logs/
*.log

# MLflow
mlruns/
mlflow.db

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Database
*.db
*.sqlite

# Testing
.pytest_cache/
.coverage
htmlcov/

# Docker
.dockerignore
EOF
print_success ".gitignore created"

# Run tests (if they exist)
if [ -d "tests" ] && [ "$(ls -A tests/*.py 2>/dev/null)" ]; then
    print_info "Running tests..."
    pytest tests/ -v
    print_success "Tests passed"
fi

# Print summary
echo ""
echo "=========================================="
echo "  Setup Complete! 🎉"
echo "=========================================="
echo ""
echo "Next steps:"
echo ""
echo "1. Edit .env file and add your API keys:"
echo "   ${YELLOW}nano .env${NC}"
echo ""
echo "2. Start the FastAPI backend:"
echo "   ${YELLOW}uvicorn app.api.main:app --reload${NC}"
echo ""
echo "3. In another terminal, start Streamlit:"
echo "   ${YELLOW}streamlit run app/dashboard/app.py${NC}"
echo ""
echo "4. (Optional) Start MLflow:"
echo "   ${YELLOW}mlflow server --backend-store-uri sqlite:///mlflow.db --host 0.0.0.0${NC}"
echo ""
echo "5. (Optional) Start Prefect:"
echo "   ${YELLOW}prefect server start${NC}"
echo ""
echo "Or use Docker Compose:"
echo "   ${YELLOW}docker-compose up -d${NC}"
echo ""
echo "Access points:"
echo "  • Streamlit Dashboard: http://localhost:8501"
echo "  • FastAPI Docs: http://localhost:8000/docs"
echo "  • MLflow UI: http://localhost:5000"
echo "  • Prefect UI: http://localhost:4200"
echo ""
echo "Documentation: README.md"
echo "=========================================="
echo ""