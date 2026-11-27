#!/usr/bin/env bash

set -e
# run migration before fastapi
alembic upgrade head &

# run fastapi
uvicorn main:app --host 0.0.0.0 --port "$PORT"