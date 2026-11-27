#!/usr/bin/env bash

set -e
PORT=${PORT:-8000}

# Run pending migrations before starting the API server
alembic upgrade head

# Start FastAPI
uvicorn main:app --host 0.0.0.0 --port "$PORT"