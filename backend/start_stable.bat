@echo off
echo Starting Enterprise RAG Backend (Stable Mode)...
echo.
echo Server will run at: http://localhost:8000
echo Health check: http://localhost:8000/health
echo API docs: http://localhost:8000/docs
echo.
echo Press Ctrl+C to stop the server
echo.
uvicorn main:app --host 0.0.0.0 --port 8000