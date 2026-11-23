# AI Voice Agent Backend

An enterprise-ready AI voice agent platform built with Python, FastAPI, and Pipecat. The platform handles real-time telephony calls (inbound/outbound via Exotel), automated appointment scheduling with Google Calendar, customer and lead management, post-call transcription and LLM summarization, and automated follow-ups.

---

## Table of Contents

- [Roadmap](ROADMAP.md)
- [System Architecture](#system-architecture)
  - [Voice Pipeline Flow](#voice-pipeline-flow)
- [Database Architecture](#database-architecture)
  - [Schema Overview](#schema-overview)
  - [Entity-Relationship Diagram](#entity-relationship-diagram)
  - [Table Specifications](#table-specifications)
- [Directory Structure](#directory-structure)
- [API Specifications](#api-specifications)
- [Technology Stack](#technology-stack)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Environment Configuration](#environment-configuration)
  - [Database Migrations](#database-migrations)
  - [Running the Application](#running-the-application)

---

## System Architecture

### Voice Pipeline Flow

Incoming calls arrive via Exotel and are routed via WebSockets directly into the FastAPI application. Pipecat orchestrates audio transport, speech recognition, LLM inference, and speech synthesis in real time.

```mermaid
flowchart TD
    A["Customer Phone Call"] -->|"Telephony Audio"| B["Exotel"]
    B -->|"WebSocket Stream (/ws)"| C["FastAPI Server"]
    C --> D["Pipecat Voice Pipeline"]
    
    subgraph Pipeline ["Real-Time Voice Pipeline"]
        D --> E["Deepgram STT (Audio to Text)"]
        E --> F["LLM (Groq / OpenAI)"]
        F -->|"Tool Call (Check / Book Slots)"| G["FastAPI Backend Services"]
        G -->|"Availability / Confirmation"| F
        F --> H["Deepgram / ElevenLabs TTS (Text to Speech)"]
    end
    
    H -->|"Synthesized Audio"| B
    B -->|"Voice Audio"| A
    
    subgraph Persistence ["Data Persistence & Post-Call"]
        C -->|"Turn-by-turn"| I["call_transcripts"]
        C -->|"Call Metadata"| J["calls"]
        C -->|"Customer Info"| K["customers"]
        C -->|"Post-call LLM analysis"| L["call_summaries"]
        G --> M["appointments"]
        G --> N["follow_ups"]
    end
```

### End-to-End Call Lifecycle

1. **Call Ingestion**: Exotel opens a WebSocket connection to `/ws` with call metadata (Call SID, caller number, business number).
2. **Customer Identification**: The backend checks for an existing customer record by phone number. If not found, a new customer record is created.
3. **Call Initiation**: A new record is created in `calls` with status `in_progress`.
4. **Conversation Turn Management**:
   - Audio chunks stream through Deepgram STT.
   - Transcribed text passes to the LLM with prompt context and tool definitions.
   - When tools are invoked, backend services execute business logic (checking Google Calendar, creating appointments).
   - Responses stream through TTS back to the customer via WebSocket.
   - Each completed turn is stored in `call_transcripts`.
5. **Call Finalization**:
   - Telephony disconnect updates call status (`completed`, `failed`), `end_time`, and `duration`.
   - The transcript is processed by an LLM to extract a concise summary, customer intent, and call outcome, which are stored in `call_summaries`.
   - If an appointment was booked, it is saved in `appointments`. If callback was requested or the call was unresolved, a task is created in `follow_ups`.

---

## Database Architecture

### Schema Overview

The database uses PostgreSQL with UUID primary keys and standard foreign key relations to maintain data integrity.

### Entity-Relationship Diagram

```mermaid
erDiagram
    CUSTOMERS ||--o{ CALLS : "places/receives"
    CUSTOMERS ||--o{ LEADS : "associated with"
    CUSTOMERS ||--o{ APPOINTMENTS : "books"
    CUSTOMERS ||--o{ FOLLOW_UPS : "assigned to"
    CALLS ||--o{ CALL_TRANSCRIPTS : "contains"
    CALLS ||--o| CALL_SUMMARIES : "summarized by"
    CALLS ||--o{ APPOINTMENTS : "originates"
    CALLS ||--o{ FOLLOW_UPS : "triggers"

    CUSTOMERS {
        uuid id PK
        varchar name
        varchar phone_number UK
        varchar email
        timestamp created_at
        timestamp updated_at
    }

    CALLS {
        uuid id PK
        uuid customer_id FK
        varchar call_sid UK
        varchar call_direction
        varchar from_number
        varchar to_number
        varchar call_status
        timestamp start_time
        timestamp end_time
        integer duration
        timestamp created_at
    }

    CALL_TRANSCRIPTS {
        uuid id PK
        uuid call_id FK
        varchar speaker
        text message
        timestamp timestamp
    }

    CALL_SUMMARIES {
        uuid id PK
        uuid call_id FK
        text summary
        varchar customer_intent
        varchar outcome
        timestamp created_at
    }

    APPOINTMENTS {
        uuid id PK
        uuid customer_id FK
        uuid call_id FK
        date appointment_date
        time appointment_time
        varchar status
        text notes
        timestamp created_at
    }

    LEADS {
        uuid id PK
        uuid customer_id FK
        varchar source
        text interest
        varchar status
        timestamp created_at
    }

    FOLLOW_UPS {
        uuid id PK
        uuid customer_id FK
        uuid call_id FK
        timestamp scheduled_at
        varchar status
        integer attempt_count
        text notes
    }

    BUSINESS_SETTINGS {
        uuid id PK
        varchar business_name
        varchar business_phone
        jsonb business_hours
        varchar timezone
        text greeting_message
        timestamp created_at
    }
```

### Table Specifications

#### 1. `customers`
Stores master profile information for individuals who interact with the business.

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key |
| `name` | VARCHAR | Customer name |
| `phone_number` | VARCHAR | Unique phone number (E.164 format) |
| `email` | VARCHAR | Customer email address |
| `created_at` | TIMESTAMP | Record creation timestamp |
| `updated_at` | TIMESTAMP | Last update timestamp |

#### 2. `calls`
Stores metadata for every inbound and outbound telephone session.

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key |
| `customer_id` | UUID | Foreign key referencing `customers.id` |
| `call_sid` | VARCHAR | Unique telephony provider call SID (e.g. Exotel) |
| `call_direction` | VARCHAR | `inbound` or `outbound` |
| `from_number` | VARCHAR | Caller phone number |
| `to_number` | VARCHAR | Destination / business phone number |
| `call_status` | VARCHAR | `in_progress`, `completed`, `missed`, `failed` |
| `start_time` | TIMESTAMP | Timestamp when call connected |
| `end_time` | TIMESTAMP | Timestamp when call disconnected |
| `duration` | INTEGER | Total call duration in seconds |
| `created_at` | TIMESTAMP | Record creation timestamp |

#### 3. `call_transcripts`
Stores discrete conversation turns between caller and voice assistant.

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key |
| `call_id` | UUID | Foreign key referencing `calls.id` |
| `speaker` | VARCHAR | `customer` or `assistant` |
| `message` | TEXT | Utterance content |
| `timestamp` | TIMESTAMP | Turn timestamp |

#### 4. `call_summaries`
Stores LLM-generated summaries and structured intent classifications post-call.

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key |
| `call_id` | UUID | Unique foreign key referencing `calls.id` |
| `summary` | TEXT | Synthesized conversation summary |
| `customer_intent` | VARCHAR | Primary intent (e.g. `appointment_booking`, `inquiry`) |
| `outcome` | VARCHAR | Call result (e.g. `booking_confirmed`, `callback_requested`) |
| `created_at` | TIMESTAMP | Record creation timestamp |

#### 5. `appointments`
Tracks scheduled appointments and their lifecycle states.

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key |
| `customer_id` | UUID | Foreign key referencing `customers.id` |
| `call_id` | UUID | Foreign key referencing `calls.id` (optional) |
| `appointment_date` | DATE | Scheduled booking date |
| `appointment_time` | TIME | Scheduled booking time |
| `status` | VARCHAR | `pending`, `confirmed`, `cancelled`, `completed` |
| `notes` | TEXT | Additional notes or requirements |
| `created_at` | TIMESTAMP | Record creation timestamp |

#### 6. `leads`
Tracks commercial interest and sales qualification status.

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key |
| `customer_id` | UUID | Foreign key referencing `customers.id` |
| `source` | VARCHAR | Origin (`inbound_call`, `outbound_campaign`, `web`) |
| `interest` | TEXT | Services or products requested |
| `status` | VARCHAR | `new`, `contacted`, `qualified`, `converted`, `lost` |
| `created_at` | TIMESTAMP | Record creation timestamp |

#### 7. `follow_ups`
Manages scheduled callback reminders and retry actions.

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key |
| `customer_id` | UUID | Foreign key referencing `customers.id` |
| `call_id` | UUID | Foreign key referencing `calls.id` (optional) |
| `scheduled_at` | TIMESTAMP | Target execution timestamp |
| `status` | VARCHAR | `pending`, `completed`, `cancelled` |
| `attempt_count` | INTEGER | Number of retry attempts made |
| `notes` | TEXT | Context or outcome notes |

#### 8. `business_settings`
Configures business-level operating parameters and AI behavior.

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key |
| `business_name` | VARCHAR | Operating entity name |
| `business_phone` | VARCHAR | Main telephony DID |
| `business_hours` | JSONB | Weekly schedule and operating hours |
| `timezone` | VARCHAR | Business timezone (e.g. `Asia/Kolkata`) |
| `greeting_message` | TEXT | Initial voice prompt script |
| `created_at` | TIMESTAMP | Record creation timestamp |

---

## Directory Structure

```text
voice-agent/
│
├── backend/
│   ├── app/
│   │   ├── main.py                    # Application entrypoint & WebSocket handler
│   │   │
│   │   ├── core/                      # Configuration and database connectivity
│   │   │   ├── config.py              # Environment settings (Pydantic Settings)
│   │   │   └── database.py            # SQLAlchemy engine, session maker, and Base
│   │   │
│   │   ├── database/
│   │   │   ├── models/                # SQLAlchemy ORM models
│   │   │   └── cruds/                 # Database query abstractions
│   │   │
│   │   ├── schemas/                   # Pydantic request/response models
│   │   │   ├── calls.py
│   │   │   ├── customers.py
│   │   │   ├── appointments.py
│   │   │   └── leads.py
│   │   │
│   │   ├── services/                  # Business logic layer
│   │   │   ├── customer_service.py
│   │   │   ├── call_service.py
│   │   │   └── appointment_service.py
│   │   │
│   │   ├── tools/                     # LLM function tools for voice agent
│   │   │   └── customer_tools.py
│   │   │
│   │   ├── voice/                     # Voice pipeline orchestrator
│   │   │   ├── bot.py                 # Pipecat bot runner
│   │   │   ├── pipeline.py            # STT, LLM, TTS pipeline definition
│   │   │   ├── transport.py           # WebSocket audio transport
│   │   │   ├── handlers.py            # Frame event handlers
│   │   │   └── prompts.py             # System prompts and conversational rules
│   │   │
│   │   ├── integrations/              # External service adapters
│   │   │   ├── calendar/              # Google Calendar API client
│   │   │   ├── telephony/             # Exotel REST client (outbound calls & SMS)
│   │   │   └── tts/                   # Custom voice adapters (Sarvam AI)
│   │   │
│   │   └── api/                       # REST API route handlers
│   │       └── v1/
│   │           ├── customers.py
│   │           ├── calls.py
│   │           ├── appointments.py
│   │           ├── leads.py
│   │           └── follow_ups.py
│   │
│   ├── alembic/                       # Database schema migrations
│   │   ├── versions/
│   │   └── env.py
│   ├── alembic.ini                    # Alembic configuration
│   ├── requirements.txt               # Backend Python dependencies
│   └── .env                           # Environment variables
│
└── frontend/                          # Management dashboard (React)
```

---

## API Specifications

### Core Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Root health check |
| `GET` | `/health` | System health and dependency status |
| `WS` | `/ws` | Telephony WebSocket stream endpoint |
| `POST` | `/webhooks/voice` | Webhook receiver for telephony events |

### Customer Management

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/customers` | List all customers with pagination |
| `GET` | `/api/v1/customers/{id}` | Retrieve detailed customer profile |
| `PUT` | `/api/v1/customers/{id}` | Update customer details |

### Call Operations & Analytics

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/calls` | List call records with status and filters |
| `GET` | `/api/v1/calls/{id}` | Get call details by database UUID |
| `GET` | `/api/v1/calls/sid/{call_sid}` | Get call details by Exotel SID |
| `GET` | `/api/v1/calls/{id}/transcripts` | Retrieve full turn-by-turn conversation |
| `GET` | `/api/v1/calls/{id}/summary` | Retrieve AI summary, intent, and outcome |

### Appointments

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/appointments` | List all booked appointments |
| `POST` | `/api/v1/appointments` | Create a new appointment |
| `PUT` | `/api/v1/appointments/{id}` | Update an existing appointment status |
| `POST` | `/api/v1/appointments/availability` | Check available appointment slots |

### Leads & Follow-ups

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/leads` | List leads by stage (`new`, `qualified`, `converted`) |
| `GET` | `/api/v1/follow-ups` | List pending and scheduled follow-ups |
| `POST` | `/api/v1/follow-ups` | Schedule a manual or automated follow-up |

---

## Technology Stack

| Layer | Technology |
|---|---|
| **Web Framework** | Python 3.10+ / FastAPI / Uvicorn |
| **Voice Pipeline** | Pipecat AI |
| **Speech-to-Text (STT)** | Deepgram |
| **Language Model (LLM)** | Groq (Llama 3) / OpenAI (GPT-4o) |
| **Text-to-Speech (TTS)** | Deepgram / ElevenLabs / Sarvam AI |
| **Telephony** | Exotel (WebSockets, Indian numbers & DLT) |
| **Database** | PostgreSQL |
| **ORM & Migrations** | SQLAlchemy & Alembic |
| **Calendar Integration** | Google Calendar API |
| **Task Scheduling** | Python Cron / Celery |
| **Frontend Dashboard** | React |

---

## Getting Started

### Prerequisites

- Python 3.10 or higher
- PostgreSQL instance running locally or via Docker
- API keys for:
  - Deepgram (`DEEPGRAM_API_KEY`)
  - Groq or OpenAI (`GROQ_API_KEY` / `OPENAI_API_KEY`)
  - Exotel telephony credentials (Account SID, API Key, Token)

### Environment Configuration

Create a `.env` file in `backend/`:

```env
DATABASE_URL=postgresql://user:password@localhost:5432/voice_agent_db
DEEPGRAM_API_KEY=your_deepgram_api_key
GROQ_API_KEY=your_groq_api_key
EXOTEL_ACCOUNT_SID=your_exotel_account_sid
EXOTEL_API_KEY=your_exotel_api_key
EXOTEL_API_TOKEN=your_exotel_api_token
EXOTEL_CALLER_ID=your_registered_caller_id
```

### Database Migrations

Apply database migrations using Alembic:

```bash
cd backend
alembic upgrade head
```

### Running the Application

Start the FastAPI application with Uvicorn:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Interactive API documentation will be available at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
