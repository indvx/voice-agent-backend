# Voice Agent Backend

FastAPI backend for an AI CRM voice agent built with [Pipecat](https://github.com/pipecat-ai/pipecat), [FastMCP](https://github.com/jlowin/fastmcp), SQLAlchemy, and PostgreSQL. It handles inbound Exotel telephony WebSocket streams, runs a real-time STT/LLM/TTS voice pipeline, exposes CRM customer operations to the LLM over MCP, and tracks customers and call records in PostgreSQL.

## Features

- **Real-Time Voice Pipeline (`app/voice/`)**: Streams 8 kHz telephony audio over WebSockets (`WS /ws`) using `ExotelFrameSerializer`, Silero VAD (`SileroVADAnalyzer`), Deepgram Flux STT and TTS (`DeepgramFluxSTTService`, `DeepgramFluxTTSService`), and Groq LLM (`GroqLLMService`).
- **MCP Tool Integration (`app/tools/`)**: Automatically generates MCP tools from the FastAPI OpenAPI schema using FastMCP's `OpenAPIProvider` at `/mcp`, restricts exposed tools via an allowlist, and connects them to the Pipecat LLM context via `MCPClient`.
- **CRM & Call Tracking (`app/api/v1/`, `app/services/`, `app/database/`)**: REST APIs and service layer for managing customers and call history, plus automatic caller lookup/registration when an inbound call connects.
- **Telephony Status Webhook (`app/api/v1/webhook/`)**: Captures call completion status, duration, and recording URLs via `GET /api/v1/webhooks/call/status/{provider}`.
- **Database Migrations (`alembic/`)**: Alembic migration history for `customers` and `calls` tables and enums.

## Tech Stack

- **Web Framework**: FastAPI `0.165.0`, Uvicorn `0.54.0`
- **Voice AI**: `pipecat-ai==1.17.0` (Deepgram, Groq, MCP, Silero VAD)
- **MCP Server**: `fastmcp==4.2.5`
- **Database**: PostgreSQL, SQLAlchemy `2.1.9`, `psycopg` `3.3.9`, Alembic `1.20.1`
- **Config & Validation**: Pydantic `2.14.4`, `pydantic-settings==2.16.3`, `python-dotenv==1.2.4`

## Project Structure

```text
voice-agent-backend/
├── alembic/
│   ├── versions/                  # Migration scripts for customers and calls
│   └── env.py                     # Alembic environment setup
├── alembic.ini
├── app/
│   ├── api/v1/
│   │   ├── webhook/
│   │   │   └── call_webhook.py    # Call status webhook endpoint
│   │   ├── appointments.py        # Placeholder (not yet implemented)
│   │   ├── calls.py               # Call CRUD and query endpoints
│   │   ├── customers.py           # Customer CRUD and search endpoints
│   │   └── wehbook_routes.py      # Webhook router registration
│   ├── core/
│   │   ├── config.py              # Environment settings loader
│   │   ├── database.py            # SQLAlchemy engine, SessionLocal, Base, get_db
│   │   └── exceptions.py          # ResourceConflictError, ResourceNotFoundError
│   ├── database/
│   │   ├── cruds/                 # Database query helpers (calls, customers)
│   │   └── models/                # SQLAlchemy models (Calls, Customer)
│   ├── enumeration/
│   │   └── calls.py               # CallDirection, CallStatus, TelephonyProvider
│   ├── integrations/              # Empty placeholders (calendar, stt, telephony, tts)
│   ├── schemas/                   # Pydantic schemas (calls, customers)
│   ├── services/
│   │   ├── appointment_service.py # Placeholder (not yet implemented)
│   │   ├── call_service.py        # Call lifecycle & persistence logic
│   │   └── customer_service.py    # Customer lookup, creation & update logic
│   ├── tools/
│   │   ├── mcp_client.py          # Pipecat MCPClient factory & connectivity test
│   │   └── mcp_server.py          # FastMCP OpenAPI tool setup & allowlist
│   ├── voice/
│   │   ├── bot.py                 # VoiceBot entrypoint and initial greeting
│   │   ├── handlers.py            # WebSocket connect/disconnect handlers
│   │   ├── pipeline.py            # Pipecat VAD -> STT -> LLM -> TTS pipeline
│   │   ├── prompts.py             # CRM assistant system prompt
│   │   └── transport.py           # FastAPIWebsocketTransport + Exotel serializer
│   └── main.py                    # FastAPI app, lifespan, exception handlers, /ws, /mcp
├── .env-copy                      # Environment variable template
├── README.md
└── requirements.txt
```

## Prerequisites

- Python 3 (environment uses Python 3.14)
- PostgreSQL database
- Groq API key (LLM)
- Deepgram API key (STT & TTS)
- A public HTTPS/WSS tunnel (such as ngrok) when receiving live Exotel WebSocket streams and webhooks

## Setup & Installation

### 1. Clone Repository

```bash
git clone https://github.com/teamprofilics/voice-agent-backend.git
cd voice-agent-backend
```

### 2. Create a virtual environment and install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure environment variables

Copy `.env-copy` to `.env` in the repository root and fill in the required values:

```bash
cp .env-copy .env
```

| Variable | Required | Description |
| --- | --- | --- |
| `BASE_URL` | Yes | Base URL of this server (used by FastMCP OpenAPI routing and `MCPClient`, e.g. `http://localhost:8000` or your public tunnel URL) |
| `LLM_API_KEY` | Yes | Groq API key used by `GroqLLMService` |
| `MODEL_NAME` | Yes | Groq model name passed to `GroqLLMService` |
| `DEEPGRAM_API_KEY` | No* | Deepgram API key used by `DeepgramFluxSTTService` and `DeepgramFluxTTSService` (*optional in config schema, required for voice STT/TTS) |
| `VOICE` | Yes | Deepgram Flux TTS voice identifier |
| `DATABASE_URL` | Yes | PostgreSQL SQLAlchemy connection URL |

> **Database driver note**: `requirements.txt` installs `psycopg` (`psycopg[binary]`), which uses the `postgresql+psycopg://...` URL scheme. If your `DATABASE_URL` uses `postgresql+psycopg2://...` (as shown in `.env-copy`), make sure `psycopg2` / `psycopg2-binary` is installed or switch the scheme to `postgresql+psycopg://`.

### 4. Run database migrations

Run Alembic from the `voice-agent-backend/` directory (so `alembic/env.py` can resolve `app/` and `.env`):

```bash
alembic upgrade head
```

### 5. Start the server

Run Uvicorn from `voice-agent-backend/` with `--app-dir app` so imports like `core.*`, `voice.*`, `api.*`, and `tools.*` resolve while `.env` is read from the working directory:

```bash
uvicorn main:app --app-dir app --host 0.0.0.0 --port 8000 --reload
```

Interactive API documentation will be available at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Architecture & Call Flow

1. **Startup & MCP Registration (`app/main.py`, `app/tools/mcp_server.py`)**:
   - During application lifespan startup, `register_crm_tools` converts the FastAPI OpenAPI spec into MCP tools via `OpenAPIProvider` using `settings.base_url`.
   - The MCP ASGI app is mounted at `/mcp`.
   - Only tools listed in `ALLOWED_TOOLS` remain enabled:
     - `get_customer_by_phone_number_api_v1_customers_phone`
     - `get_customer_by_id_api_v1_customers`
     - `update_customer_details_api_v1_customers`

2. **Inbound Voice Call (`WS /ws`, `app/voice/`)**:
   - `parse_telephony_websocket` inspects the incoming stream. Transports other than `"exotel"` are rejected with WebSocket close code `1003`.
   - `CallService.handle_call_start` looks up or registers the `Customer` by caller phone number (defaulting to `"anonymous"` if absent) and creates an `inbound` / `connected` `Calls` record.
   - `VoiceBot` initializes `FastAPIWebsocketTransport` with `ExotelFrameSerializer` (`add_wav_header=False`) at 8 kHz audio sample rate, sends an initial greeting (personalized with `customer.name` when available), and runs the Pipecat pipeline:
     ```text
     Exotel Audio In -> Silero VAD -> Deepgram Flux STT -> Groq LLM (+ MCP Tools) -> Deepgram Flux TTS -> Exotel Audio Out
     ```
   - `SYSTEM_PROMPT` injects `customer_id` and `customer_phone_number` so the assistant fetches existing details first, asks for missing name/email one question at a time, and confirms before updating the CRM.

3. **Call Completion Webhook (`GET /api/v1/webhooks/call/status/{provider}`)**:
   - Parses `CallSid`, `Stream[Status]`, `Stream[Duration]`, and `Stream[RecordingUrl]` query parameters and updates the call record's `call_status`, `duration`, `recording_url`, and computed `end_time`.

## API Endpoints

### Health, WebSocket & MCP

| Method / Protocol | Path | Description |
| --- | --- | --- |
| `GET` | `/` | Health check (`{"message": "AI Voice Agent API is running"}`) |
| `WS` | `/ws` | Exotel telephony WebSocket endpoint |
| `MOUNT` | `/mcp` | FastMCP HTTP endpoint exposing allowed CRM tools |

### Customers (`/api/v1/customers`)

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/api/v1/customers/` | Create a customer (`phone_number`, optional `name`, `email`) |
| `GET` | `/api/v1/customers/` | List customers with search (`search_query`), `customer_id`, sorting (`sort_by`, `sort_order`), and pagination (`page`, `limit`) |
| `GET` | `/api/v1/customers/phone/{phone_number}` | Retrieve a customer by phone number |
| `GET` | `/api/v1/customers/{id}` | Retrieve a customer by UUID |
| `PATCH` | `/api/v1/customers/{customer_id}` | Update customer `phone_number`, `name`, and/or `email` |
| `DELETE` | `/api/v1/customers/{id}` | Delete a customer (cascades to call records) |

### Calls (`/api/v1/calls`)

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/api/v1/calls/` | Create a call record |
| `GET` | `/api/v1/calls/` | List calls with optional filters (`call_status`, `call_direction`, `customer_id`, `telephony`, `page`, `limit`) |
| `GET` | `/api/v1/calls/sid/{call_sid}` | Retrieve a call by telephony `call_sid` |
| `GET` | `/api/v1/calls/customer/{id}` | List all calls for a customer |
| `GET` | `/api/v1/calls/{call_id}` | Retrieve a call by UUID |
| `PATCH` | `/api/v1/calls/{call_id}` | Update call status, `end_time`, or `duration` |
| `DELETE` | `/api/v1/calls/{call_id}` | Delete a call record |

### Webhooks (`/api/v1/webhooks/call`)

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/v1/webhooks/call/status/{provider}` | Update call status, duration, and recording URL from telephony query params (`provider`: `exotel`, `twilio`, `plivo`, `telnyx`) |

## Database Schema

- **`customers`**: `id` (UUID PK), `name` (nullable string), `phone_number` (unique indexed string, non-null), `email` (nullable string), `created_at`, `updated_at`.
- **`calls`**: `id` (UUID PK), `customer_id` (UUID FK -> `customers.id`), `call_sid` (unique indexed string), `telephony` (`exotel`, `twilio`, `plivo`, `telnyx`), `call_direction` (`inbound`, `outbound`), `from_number`, `to_number`, `call_status` (`initiated`, `ringing`, `connected`, `completed`, `failed`, `busy`, `not-answered`), `start_time`, `end_time`, `duration`, `recording_url`, `created_at`, `updated_at`.

## Verifying MCP Tool Discovery

With the FastAPI server running and `BASE_URL` configured in `.env`, you can verify MCP connectivity and inspect discovered tools:

```bash
PYTHONPATH=app python -m tools.mcp_client
```

## Error Handling

`app/main.py` maps domain and database exceptions to JSON HTTP responses:

- `ValueError` / `SQLAlchemy DataError` -> `400 Bad Request`
- `ResourceNotFoundError` -> `404 Not Found`
- `ResourceConflictError` / `SQLAlchemy IntegrityError` -> `409 Conflict`
