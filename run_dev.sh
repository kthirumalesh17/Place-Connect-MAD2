#!/bin/bash

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${YELLOW}========================================${NC}"
echo -e "${YELLOW}Placement Portal - Development Setup${NC}"
echo -e "${YELLOW}========================================${NC}"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}Creating virtual environment...${NC}"
    python -m venv venv
fi

# Activate virtual environment
echo -e "${YELLOW}Activating virtual environment...${NC}"
source venv/bin/activate

# Install dependencies
echo -e "${YELLOW}Installing dependencies...${NC}"
pip install -r requirements.txt -q

# Check if Redis is running
echo -e "${YELLOW}Checking Redis connection...${NC}"
if ! redis-cli ping > /dev/null 2>&1; then
    echo -e "${RED}WARNING: Redis is not running!${NC}"
    echo -e "${YELLOW}To use caching and Celery tasks, start Redis:${NC}"
    echo -e "${GREEN}  redis-server${NC}"
    echo ""
fi

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo -e "${YELLOW}Creating .env file from template...${NC}"
    cp .env.example .env
    echo -e "${GREEN}.env file created. Please update with your configuration.${NC}"
fi

# Create uploads directory
mkdir -p static/uploads/resumes

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Starting Placement Portal Services${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# Function to handle cleanup on exit
cleanup() {
    echo ""
    echo -e "${YELLOW}Shutting down services...${NC}"
    kill $FLASK_PID 2>/dev/null
    kill $CELERY_PID 2>/dev/null
    wait $FLASK_PID 2>/dev/null
    wait $CELERY_PID 2>/dev/null
    echo -e "${GREEN}All services stopped.${NC}"
    exit 0
}

# Trap EXIT and SIGINT signals
trap cleanup EXIT SIGINT

# Start Flask development server
echo -e "${GREEN}Starting Flask development server...${NC}"
echo -e "${YELLOW}Flask will be available at: http://localhost:5001${NC}"
echo -e "${YELLOW}(Port 5001 used — macOS AirPlay Receiver occupies 5000)${NC}"
python app.py &
FLASK_PID=$!

# Wait a moment before starting Celery
sleep 2

# Start Celery worker (if Redis is available)
if redis-cli ping > /dev/null 2>&1; then
    echo -e "${GREEN}Starting Celery worker...${NC}"
    celery -A celery_tasks worker --loglevel=info &
    CELERY_PID=$!
    echo -e "${GREEN}Celery worker started with PID $CELERY_PID${NC}"
else
    echo -e "${YELLOW}Skipping Celery worker (Redis not available)${NC}"
fi

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Services running! Press Ctrl+C to stop${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# Wait for all background processes
wait
