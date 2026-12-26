#!/usr/bin/env bash
set -e

echo "========================================================"
echo "      Starting Atlas Knowledge Enterprise RAG"
echo "========================================================"

# Backend setup
if [ ! -d "backend/.venv" ]; then
    echo "Creating Python virtual environment in backend/.venv..."
    python3 -m venv backend/.venv
fi

source backend/.venv/bin/activate
pip install -r backend/requirements.txt

# Start backend in background
cd backend
python run.py &
BACKEND_PID=$!
cd ..

# Frontend setup
cd frontend
if [ ! -d "node_modules" ]; then
    npm install
fi

npm run dev &
FRONTEND_PID=$!
cd ..

echo "Backend PID: $BACKEND_PID | Frontend PID: $FRONTEND_PID"
echo "Atlas Knowledge Frontend: http://localhost:5173"
echo "Atlas Knowledge API Docs: http://127.0.0.1:8000/docs"

wait $BACKEND_PID $FRONTEND_PID
