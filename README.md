# Voice Agent Backend

FastAPI backend for an AI CRM voice agent built with [Pipecat](https://github.com/pipecat-ai/pipecat), [FastMCP](https://github.com/jlowin/fastmcp), SQLAlchemy, and PostgreSQL. It handles inbound and outbound Exotel telephony streams over WebSockets, runs a configurable real-time STT/LLM/TTS voice pipeline, exposes CRM customer operations to the LLM over MCP, and persists customers and call records in PostgreSQL.

## Features

- **Real-Time Voice Pipeline (`app/voice/`)**: Streams 8 kHz Exotel telephony audio (`WS /ws/exotel`) and 16 kHz local browser audio (`WS /ws/local`) over a unified WebSocket endpoint (`WS /ws/{transport}`) using `ExotelFrameSerializer` / `LocalBrowserSerializer`, Silero VAD (`SileroVADAnalyzer`), and configurable STT, LLM, and TTS services.
- **Modular AI Providers (`app/integrations/`)**: Switch LLM, STT, and TTS providers independently via environment variables:
  - **LLM (`LLM_PROVIDER`)**: `groq` (default), `openai`, `openrouter`
  - **STT (`STT_PROVIDER`)**: `deepgram_flux` (default), `deepgram`, `groq`
  - **TTS (`TTS_PROVIDER`)**: `deepgram_flux` (default), `deepgram`, `groq`
- **Inbound & Outbound Telephony (`app/integrations/telephony/`, `app/services/call_service.py`)**: Automatically looks up or creates callers on inbound calls and dials outbound calls through Exotel (`POST /api/v1/calls/outbound`) with optional call `purpose` context and dedicated outbound prompts/greetings.
- **MCP Tool Integration (`app/tools/`)**: Generates MCP tools from the FastAPI OpenAPI schema using FastMCP's `OpenAPIProvider` mounted at `/mcp`, restricts exposed tools via `ALLOWED_TOOLS`, and connects them to the Pipecat LLM context via `MCPClient`.
- **CRM & Call Tracking (`app/api/v1/`, `app/services/`, `app/database/`)**: REST APIs and service layer for managing customers (including `preferred_language` and `contact_preference`) and call history.
- **Call Transcript & AI Summary (`app/voice/`, `app/services/summary_service.py`)**: Captures chronological user/assistant conversation turns during live calls, generates a concise post-call summary using `BaseLLM` / Pipecat `run_inference`, and exposes `GET /api/v1/calls/{call_id}/transcript` and `POST /api/v1/calls/{call_id}/summary`.
- **Telephony Status Webhooks (`app/api/v1/webhook/`)**: Captures call completion status, duration, and recording URLs via `GET` and `POST /api/v1/webhooks/call/status/{provider}` (supports query params, form data, and JSON payloads with provider status normalization).
- **Database Migrations (`alembic/`)**: Alembic migration history for `customers` and `calls` tables, enums, timezone-aware timestamps, and cascade deletes.

## Tech Stack

- **Web Framework**: FastAPI (`fastapi[standard]==0.165.0`), Uvicorn `0.54.0`
- **Voice AI**: `pipecat-ai==1.17.0` (`deepgram`, `elevenlabs`, `groq`, `openai`, `mcp`), Silero VAD (`onnxruntime`)
- **MCP Server**: `fastmcp==4.2.5`
- **HTTP & Config**: `httpx>=0.27.0`, `pyyaml>=6.0.1`, Pydantic `2.14.4`, `pydantic-settings==2.16.3`, `python-dotenv==1.2.4`
- **Database**: PostgreSQL, SQLAlchemy `2.1.9`, `psycopg` `3.3.9` (`psycopg[binary]`), Alembic `1.20.1`

## Project Structure

```text
backend/
├── alembic/
│   ├── versions/                  # Migration scripts for customers and calls
│   └── env.py                     # Alembic environment setup
├── app/
│   ├── api/v1/
│   │   ├── webhook/
│   │   │   └── call_webhook.py    # GET & POST call status webhook endpoints
│   │   ├── appointments.py        # Placeholder (not yet implemented)
│   │   ├── calls.py               # Call CRUD, query, and outbound call endpoints
│   │   ├── customers.py           # Customer CRUD and search endpoints
│   │   └── webhook_routes.py      # Webhook router registration
│   ├── core/
│   │   ├── config.py              # Pydantic environment settings loader
│   │   ├── database.py            # SQLAlchemy engine, SessionLocal, Base, get_db, get_db_session
│   │   └── exceptions.py          # ResourceConflictError, ResourceNotFoundError, ExternalTelephonyError
│   ├── database/
│   │   ├── cruds/                 # Database query helpers (calls, customers)
│   │   └── models/                # SQLAlchemy models (Calls, Customer)
│   ├── enumeration/
│   │   ├── calls.py               # CallDirection, CallStatus, TelephonyProvider
│   │   └── customers.py           # ContactPreference (call, email, sms)
│   ├── helpers/
│   │   └── webhook.py             # Webhook payload extraction and call finalization
│   ├── integrations/
│   │   ├── calendar/
│   │   │   └── google_calendar.py # Placeholder (not yet implemented)
│   │   ├── llm/                   # BaseLLM + Groq, OpenAI, OpenRouter providers
│   │   ├── stt/                   # BaseSTT + Deepgram Flux, Deepgram, Groq providers
│   │   ├── telephony/             # Exotel outbound client, status normalizer (+ exotel_client.py placeholder)
│   │   └── tts/                   # BaseTTS + Deepgram Flux, Deepgram, Groq providers (+ sarvam.py placeholder)
│   ├── schemas/                   # Pydantic request/response schemas (calls, customers)
│   ├── services/
│   │   ├── appointment_service.py # Placeholder (not yet implemented)
│   │   ├── call_service.py        # Inbound/outbound call lifecycle & persistence logic
│   │   ├── customer_service.py    # Customer lookup, creation & update logic
│   │   ├── summary_service.py     # Post-call LLM summary generation via BaseLLM
│   │   └── utility_service.py     # Shared service helper utilities
│   ├── static/
│   │   └── brand/
│   │       └── favicon.ico        # Custom Swagger UI & browser favicon
│   ├── tools/
│   │   ├── mcp_client.py          # Pipecat MCPClient factory & connectivity test
│   │   └── mcp_server.py          # FastMCP OpenAPI tool setup & allowlist
│   └── voice/
│       ├── bot.py                 # VoiceBot entrypoint and inbound/outbound greeting
│       ├── handlers.py            # WebSocket connect/disconnect handlers
│       ├── pipeline.py            # Pipecat VAD -> STT -> LLM -> TTS pipeline
│       ├── prompts.py             # Inbound & outbound CRM assistant system prompts
│       └── transport.py           # FastAPIWebsocketTransport + ExotelFrameSerializer & LocalBrowserSerializer
├── .env-copy                      # Environment variable template
├── .gitignore                     # Ignores .venv, .env, __pycache__
├── alembic.ini                    # Alembic configuration
├── main.py                        # FastAPI app, lifespan, exception handlers, /ws, /mcp
├── README.md
├── requirements.txt
└── start.sh                       # Production startup script (migrations + uvicorn)
```

## Prerequisites

- Python 3 (environment uses Python 3.14)
- PostgreSQL database
- API keys for your chosen `LLM_PROVIDER`, `STT_PROVIDER`, and `TTS_PROVIDER`
- Exotel account credentials (`EXOTEL_*`) for live calls and outbound dialing
- A public HTTPS/WSS tunnel (such as ngrok) when receiving live Exotel WebSocket streams and status webhooks

## Setup & Installation

### 1. Clone Repository

```bash
git clone https://github.com/<username>/voice-agent-backend.git
cd voice-agent-backend
```

### 2. Create a virtual environment and install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure environment variables

Copy `.env-copy` to `.env` in the repository root and fill in your values:

```bash
cp .env-copy .env
```

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `BASE_URL` | Yes | - | Public or local base URL of this server (used by FastMCP OpenAPI routing, `MCPClient`, and Exotel `StatusCallback`, e.g. `http://localhost:8000` or your tunnel URL) |
| `DATABASE_URL` | Yes | - | PostgreSQL SQLAlchemy connection URL (`postgresql+psycopg://user:password@localhost:5432/voice_agent`) |
| `LLM_PROVIDER` | No | `groq` | LLM provider: `groq`, `openai`, or `openrouter` |
| `LLM_API_KEY` | Yes* | - | API key for the configured `LLM_PROVIDER` |
| `LLM_MODEL` | No | Provider default | Optional model override for the configured `LLM_PROVIDER` |
| `STT_PROVIDER` | No | `deepgram_flux` | STT provider: `deepgram_flux`, `deepgram`, or `groq` |
| `STT_API_KEY` | Yes* | - | API key for the configured `STT_PROVIDER` |
| `STT_MODEL` | No | Provider default | Optional model override for the configured `STT_PROVIDER` |
| `TTS_PROVIDER` | No | `deepgram_flux` | TTS provider: `deepgram_flux`, `deepgram`, or `groq` |
| `TTS_API_KEY` | Yes* | - | API key for the configured `TTS_PROVIDER` |
| `TTS_VOICE` | No | Provider default | Voice identifier for TTS |
| `TTS_MODEL` | No | Provider default | Optional TTS model override |
| `EXOTEL_ACCOUNT_SID` | Outbound | - | Exotel Account SID |
| `EXOTEL_API_KEY` | Outbound | - | Exotel API key |
| `EXOTEL_API_TOKEN` | Outbound | - | Exotel API token |
| `EXOTEL_SUBDOMAIN` | No | `api.in.exotel.com` | Exotel API cluster subdomain |
| `EXOTEL_CALLER_ID` | Outbound | - | Exotel ExoPhone / caller ID |
| `EXOTEL_APP_ID` | Outbound | - | Exotel voice flow / applet ID |
| `PORT` | No | `8000` | Port used by `start.sh` |

> **Notes**:
> - `*` `LLM_API_KEY`, `STT_API_KEY`, and `TTS_API_KEY` are optional in `app/core/config.py` so the REST API can boot without voice credentials, but they are required whenever a WebSocket voice session starts.
> - For `deepgram_flux` and `deepgram` TTS, `TTS_VOICE` is used first and falls back to `TTS_MODEL` if `TTS_VOICE` is not set. For `groq` TTS, `TTS_VOICE` and `TTS_MODEL` are passed independently.
> - `requirements.txt` installs `psycopg` (`psycopg[binary]`), which uses the `postgresql+psycopg://...` scheme.

### 4. Run database migrations

Run Alembic from the backend root (`main.py` directory) so `alembic/env.py` can resolve `app.*` and `.env`:

```bash
alembic upgrade head
```

### 5. Run the application

- **Local development** (run from the backend root after `alembic upgrade head`):
  ```bash
  uvicorn main:app --host 0.0.0.0 --port 8000 --reload
  ```
- **Production script (`start.sh`)** (runs migrations then starts Uvicorn without `--reload`, defaulting `PORT` to `8000`):
  ```bash
  chmod +x start.sh
  ./start.sh
  ```

Interactive API documentation will be available at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Architecture & Call Flow

1. **Startup & MCP Registration (`main.py`, `app/tools/mcp_server.py`)**:
   - During application lifespan startup, `register_crm_tools` converts the FastAPI OpenAPI spec into MCP tools via `OpenAPIProvider` using `settings.base_url`.
   - The MCP ASGI app is mounted at `/mcp`.
   - Only tools listed in `ALLOWED_TOOLS` remain enabled:
     - `get_customer_by_phone_number_api_v1_customers_phone`
     - `get_customer_by_id_api_v1_customers`
     - `update_customer_details_api_v1_customers`
     - `update_call_purpose_api_v1_calls`

2. **Inbound & Outbound Voice Calls (`WS /ws`, `POST /api/v1/calls/outbound`, `app/voice/`)**:
   - **Outbound**: `POST /api/v1/calls/outbound` looks up the customer, calls Exotel's `Calls/connect.json` endpoint (`app/integrations/telephony/exotel.py`) with `StatusCallback` pointing to `{BASE_URL}/api/v1/webhooks/call/status/exotel`, and persists an `outbound` / `initiated` `Calls` record with the caller-defined `purpose`.
   - **WebSocket connect**: `parse_telephony_websocket` inspects the incoming stream. Transports other than `"exotel"` are rejected with WebSocket close code `1003`.
   - `CallService.handle_call_start` either resumes an existing `Calls` row matching `call_sid` (for outbound calls, marking it `connected`) or looks up/creates the `Customer` by caller phone number (defaulting to `"anonymous"`) and creates an `inbound` / `connected` `Calls` record.
   - `VoiceBot` initializes `FastAPIWebsocketTransport` with `ExotelFrameSerializer` (`add_wav_header=False`) at 8 kHz audio sample rate, sends an inbound or outbound greeting (`build_initial_greeting`, using `call.purpose` for outbound calls), and runs the Pipecat pipeline:
     ```text
     Exotel Audio In -> Silero VAD -> STT (Deepgram Flux / Deepgram / Groq) -> LLM (+ MCP Tools: Groq / OpenAI / OpenRouter) -> TTS (Deepgram Flux / Deepgram / Groq) -> Exotel Audio Out
     ```
   - `SYSTEM_PROMPT` (inbound) and `OUTBOUND_SYSTEM_PROMPT` (outbound) inject `customer_id`, `customer_phone_number`, `preferred_language`, `contact_preference`, `call_id`, and `call_purpose`. When `preferred_language` is set, the assistant uses it by default; otherwise it auto-detects and responds in the caller's spoken language and confirms saving it.
   - During the call, `VoicePipeline` records user and assistant turns via `on_user_turn_stopped` and `on_assistant_turn_stopped` (along with the opening greeting). When the call ends, `main.py` persists `calls.transcript` and schedules background LLM summarization via `CallSummaryService.generate_summary`.

3. **Call Completion Webhook (`GET` & `POST /api/v1/webhooks/call/status/{provider}`)**:
   - Extracts parameters from query params (`GET`), form data, or JSON body (`POST`) via `app/helpers/webhook.py`.
   - Normalizes provider status (`normalize_call_status`) and duration (`parse_call_duration`), and updates `call_status`, `duration`, `recording_url`, and `end_time`.

## API Endpoints

### Health, WebSocket & MCP

| Method / Protocol | Path | Description |
| --- | --- | --- |
| `GET` | `/` | Root status (`{"message": "AI Voice Agent API is running"}`) |
| `GET` | `/health` | Health check (`{"status": "ok"}`) |
| `GET` | `/demo` | Built-in browser Voice AI demo UI (mic/speaker, live transcript, CRM, summary) |
| `WS` | `/ws/{transport}` | Unified voice WebSocket endpoint (`exotel` for 8 kHz telephony, `local` for 16 kHz browser UI) |
| `MOUNT` | `/mcp` | FastMCP HTTP endpoint exposing allowed CRM tools |

### Customers (`/api/v1/customers`)

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/api/v1/customers/` | Create a customer (`phone_number`, optional `name`, `email`, `preferred_language`, `contact_preference`) |
| `GET` | `/api/v1/customers/` | List customers with search (`search_query`), `customer_id`, `preferred_language`, `contact_preference`, sorting (`sort_by`, `sort_order`), and pagination (`page`, `limit`) |
| `GET` | `/api/v1/customers/phone/{phone_number}` | Retrieve a customer by phone number |
| `GET` | `/api/v1/customers/{customer_id}` | Retrieve a customer by UUID |
| `PATCH` | `/api/v1/customers/{customer_id}` | Update customer `phone_number`, `name`, `email`, `preferred_language`, and/or `contact_preference` |
| `DELETE` | `/api/v1/customers/{customer_id}` | Delete a customer (cascades to call records) |

### Calls (`/api/v1/calls`)

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/api/v1/calls/` | Create a call record (supports optional `purpose`) |
| `POST` | `/api/v1/calls/outbound` | Initiate an outbound Exotel call (`customer_id`, optional `purpose`) |
| `GET` | `/api/v1/calls/` | List calls with optional filters (`search`, `call_status`, `call_direction`, `customer_id`, `telephony`, `page`, `limit`) |
| `GET` | `/api/v1/calls/sid/{call_sid}` | Retrieve a call by telephony `call_sid` |
| `GET` | `/api/v1/calls/customer/{customer_id}` | List all calls for a customer |
| `GET` | `/api/v1/calls/{call_id}` | Retrieve a call by UUID (includes `transcript` and `summary`) |
| `GET` | `/api/v1/calls/{call_id}/transcript` | Retrieve a call's `transcript`, `summary`, and `purpose` |
| `POST` | `/api/v1/calls/{call_id}/summary` | Generate or regenerate the AI summary from the stored `transcript` |
| `PATCH` | `/api/v1/calls/{call_id}` | Update `call_status`, `end_time`, `duration`, `purpose`, or `recording_url` |
| `PATCH` | `/api/v1/calls/{call_id}/purpose` | Update the `purpose` of a call (exposed to the voice agent over MCP) |
| `DELETE` | `/api/v1/calls/{call_id}` | Delete a call record |

### Webhooks (`/api/v1/webhooks/call`)

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/v1/webhooks/call/status/{provider}` | Update call status, duration, and recording URL from query params (`provider`: `exotel`, `twilio`, `plivo`, `telnyx`) |
| `POST` | `/api/v1/webhooks/call/status/{provider}` | Same as `GET`, reading parameters from JSON body or form-encoded payload |

## Database Schema

- **`customers`**: `id` (UUID PK), `name` (nullable string), `phone_number` (unique indexed string, non-null), `email` (nullable string), `preferred_language` (nullable string), `contact_preference` (nullable string: `call`, `email`, `sms`), `created_at` (tz-aware), `updated_at` (tz-aware).
- **`calls`**: `id` (UUID PK), `customer_id` (UUID FK -> `customers.id` with `ON DELETE CASCADE`), `call_sid` (unique indexed string), `telephony` (`exotel`, `twilio`, `plivo`, `telnyx`, `local`), `call_direction` (`inbound`, `outbound`), `from_number`, `to_number`, `call_status` (`initiated`, `ringing`, `connected`, `completed`, `failed`, `busy`, `not-answered`), `purpose` (nullable string), `transcript` (nullable JSON array of `{role, content, timestamp, interrupted}`), `summary` (nullable text), `start_time` (tz-aware), `end_time` (tz-aware, nullable), `duration` (nullable int), `recording_url` (nullable string), `created_at` (tz-aware), `updated_at` (tz-aware).

## Verifying MCP Tool Discovery

With the FastAPI server running and `BASE_URL` configured in `.env`, verify MCP connectivity and inspect discovered tools from the backend root:

```bash
python -m app.tools.mcp_client
```

## Error Handling

`main.py` maps domain, telephony, and database exceptions to JSON HTTP responses:

- `ValueError` / `SQLAlchemy DataError` -> `400 Bad Request`
- `ResourceNotFoundError` -> `404 Not Found`
- `ResourceConflictError` / `SQLAlchemy IntegrityError` -> `409 Conflict`
- `ExternalTelephonyError` -> `502 Bad Gateway`
