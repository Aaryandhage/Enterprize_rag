@echo off
echo Starting Enterprise RAG Backend (Development Mode)...
echo.
echo Server will run at: http://localhost:8000
echo Health check: http://localhost:8000/health
echo API docs: http://localhost:8000/docs
echo.
echo Note: Server will auto-reload on file changes
echo Press Ctrl+C to stop the server
echo.
uvicorn main:app --reload --host 0.0.0.0 --port 8000 --reload-exclude "*.pyc" --reload-exclude "__pycache__/*" --reload-exclude "*.log"