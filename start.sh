#!/bin/bash

# Start the FastAPI backend server from the correct working directory
cd /app/backend
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 