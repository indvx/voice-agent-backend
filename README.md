# Voice Agent Backend

Backend for an AI voice agent that handles voice calls, saves customer details, tracks calls, and connects to AI providers for speech-to-text, text generation, and text-to-speech.

## Tech Stack

- Python
- FastAPI
- Pipecat
- FastMCP
- SQLAlchemy
- PostgreSQL
- Alembic
- Exotel
- Groq / OpenAI / OpenRouter
- Deepgram / Groq

## Features

- Customer CRUD APIs
- Call creation and tracking
- Inbound and outbound Exotel calls
- Real-time voice WebSocket support
- Speech-to-text, LLM, and text-to-speech
- MCP tools for customer and call data
- Call transcripts and summaries
- Exotel call status webhooks
- PostgreSQL database migrations

## Project Structure

```text
app/
  api/v1/            API routes
  core/              Config and database setup
  database/          Models and CRUD code
  enumeration/       Enum values
  helpers/           Helper functions
  integrations/      LLM, STT, TTS and telephony code
  schemas/           Pydantic request/response schemas
  services/          Business logic
  tools/             MCP client and server
  voice/             Voice pipeline and WebSocket handlers
alembic/             Database migrations
main.py              FastAPI entry point
requirements.txt     Python packages
start.sh             Production startup script
```

## Requirements

- Python 3
- PostgreSQL
- API keys for LLM, STT and TTS
- Exotel account for outbound calls
- Public HTTPS/WSS URL for Exotel webhooks

## Setup

### 1. Clone the project

```bash
git clone https://github.com/indvx/voice-agent-backend.git
cd voice-agent-backend
```

### 2. Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
```

Windows:

```bash
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Add environment variables

Create `.env` from the example:

```bash
cp .env-copy .env
```

Update the values inside `.env`.

```env
BASE_URL=http://localhost:8000
DATABASE_URL=postgresql+psycopg://postgres:password@localhost:5432/voice_agent

LLM_PROVIDER=groq
LLM_API_KEY=
LLM_MODEL=

STT_PROVIDER=deepgram_flux
STT_API_KEY=
STT_MODEL=

TTS_PROVIDER=deepgram_flux
TTS_API_KEY=
TTS_VOICE=
TTS_MODEL=
```

For outbound Exotel calls, add:

```env
EXOTEL_ACCOUNT_SID=
EXOTEL_API_KEY=
EXOTEL_API_TOKEN=
EXOTEL_SUBDOMAIN=api.in.exotel.com
EXOTEL_CALLER_ID=
EXOTEL_APP_ID=
```

### 5. Run database migrations

```bash
alembic upgrade head
```

### 6. Start the server

Development:

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Production:

```bash
chmod +x start.sh
./start.sh
```

API docs:

- Swagger: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## How a Call Works

```text
Exotel audio
  -> WebSocket
  -> Voice activity detection
  -> Speech-to-text
  -> LLM
  -> MCP tools
  -> Text-to-speech
  -> Exotel audio
```

The backend accepts Exotel voice audio through:

```text
/ws/exotel
```

Local browser audio is available through:

```text
/ws/local
```

For inbound calls, the backend checks whether the caller already exists. If not, it creates a customer record.

For outbound calls, use:

```text
POST /api/v1/calls/outbound
```

Example request body:

```json
{
  "customer_id": "customer-uuid",
  "purpose": "Follow-up call"
}
```

## API Routes

### Customers

```text
POST   /api/v1/customers/
GET    /api/v1/customers/
GET    /api/v1/customers/phone/{phone_number}
GET    /api/v1/customers/{customer_id}
PATCH  /api/v1/customers/{customer_id}
DELETE /api/v1/customers/{customer_id}
```

### Calls

```text
POST   /api/v1/calls/
POST   /api/v1/calls/outbound
GET    /api/v1/calls/
GET    /api/v1/calls/sid/{call_sid}
GET    /api/v1/calls/customer/{customer_id}
GET    /api/v1/calls/{call_id}
GET    /api/v1/calls/{call_id}/transcript
POST   /api/v1/calls/{call_id}/summary
PATCH  /api/v1/calls/{call_id}
PATCH  /api/v1/calls/{call_id}/purpose
DELETE /api/v1/calls/{call_id}
```

### Call Status Webhooks

```text
GET  /api/v1/webhooks/call/status/{provider}
POST /api/v1/webhooks/call/status/{provider}
```

## MCP Tools

The voice agent can use these tools during a call:

- Search customer by phone number
- Search customer by ID
- Update customer details
- Update call purpose

Check MCP tools:

```bash
python -m app.tools.mcp_client
```

## Database Tables

### customers

- `id`
- `name`
- `phone_number`
- `email`
- `preferred_language`
- `contact_preference`

Phone numbers must be unique.

### calls

- `id`
- `customer_id`
- `call_sid`
- `telephony`
- `call_direction`
- `call_status`
- `purpose`
- `duration`
- `transcript`
- `summary`
- `recording_url`
- `start_time`
- `end_time`

Deleting a customer also deletes all their call records.

## Troubleshooting

**Voice call does not start**

Check:

- LLM API key
- STT API key
- TTS API key
- Provider names in `.env`
- Exotel credentials

**Exotel cannot connect**

Make sure `BASE_URL` points to a public HTTPS/WSS URL.

**Database error**

Check `DATABASE_URL` and run:

```bash
alembic upgrade head
```

**MCP tools are missing**

Check `ALLOWED_TOOLS` in your environment and restart the server.
